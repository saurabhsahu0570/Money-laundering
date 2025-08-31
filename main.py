import pandas as pd
import traceback
from flask import Flask, render_template, jsonify, request
from datetime import datetime

# --- SABHI ANALYSIS MODULES IMPORT KAREIN ---
from database import graph, clear_database
from data_analysis.connection_analysis import build_graph_from_data
from data_analysis.ml_analysis import train_and_predict_scores
from data_analysis.behavioral_analysis import get_rule_based_reasons
from data_analysis.geo_intelligence import get_geo_data
from data_generation import generate_curated_data

app = Flask(__name__)

def combine_analysis_results(df):
    """
    ML scores aur Rule-based reasons ko ek final hybrid score aur unified reason list mein combine karta hai.
    """
    print("Combining ML and Rule-based analysis into a hybrid model...")
    ml_weight = 0.6
    rule_based_weight = 0.4
    df['rule_based_score'] = df['reasons'].apply(lambda r: 0.0 if "Normal Activity" in r else min(1.0, 0.25 * len(r)))
    df['suspicion_score'] = (df['ml_suspicion_score'] * ml_weight) + (df['rule_based_score'] * rule_based_weight)
    df['final_reasons'] = df.apply(lambda row: list(set(row['reasons'] + row['ml_reasons'])), axis=1)
    df['final_reasons'] = df['final_reasons'].apply(
        lambda reasons: sorted([r for r in reasons if r != "Normal Activity"]) if len(reasons) > 1 else ["Normal Activity"]
    )
    print("✅ Hybrid scoring complete.")
    return df

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/graph-data')
def get_graph_data():
    try:
        if not graph: return jsonify({"error": "DB connection failed."}), 500
        
        print("\n--- Starting Full Analysis Pipeline ---")
        raw_data = generate_curated_data()
        geo_enriched_data = get_geo_data(raw_data)
        rule_based_data = get_rule_based_reasons(geo_enriched_data.copy())
        final_data = train_and_predict_scores(rule_based_data)
        processed_data = combine_analysis_results(final_data)

        max_score = processed_data['suspicion_score'].max()
        if max_score > 0: 
            processed_data['suspicion_score'] = processed_data['suspicion_score'] / max_score
        processed_data['suspicion_score'] = processed_data['suspicion_score'].clip(lower=0.05)

        processed_data['reason_str'] = processed_data['final_reasons'].apply(lambda x: ", ".join(x))
        
        clear_database()
        build_graph_from_data(processed_data.rename(columns={'reason_str': 'reason'}))
        
        print("Running graph analytics for network detection...")
        try:
            graph.run("CALL gds.graph.drop('amlGraph', false)")
            graph.run("CALL gds.graph.project('amlGraph', 'Account', { SENT_MONEY_TO: { orientation: 'NATURAL' } })")
            graph.run("CALL gds.louvain.write('amlGraph', { writeProperty: 'communityId' })")
            print("✅ Community detection complete.")
        except Exception as gds_e:
            print(f"⚠️ GDS Error: {gds_e}. Community detection failed.")

        query = "MATCH (n) OPTIONAL MATCH (n)-[r]-(m) RETURN n, r, m"
        results = graph.run(query).data()
        
        nodes_set, edges, connection_counts = {}, [], {}
        for record in results:
            for node_alias in ['n', 'm']:
                if record[node_alias] is None: continue
                node_data, node_id = dict(record[node_alias]), record[node_alias].get('id')
                if node_id and node_id not in nodes_set:
                    reasons_list = node_data.get('reason', 'Normal Activity').split(', ')
                    nodes_set[node_id] = {
                        "id": node_id, "group": list(record[node_alias].labels)[0],
                        "suspicion_score": node_data.get('suspicion_score'),
                        "city": node_data.get('city'), "country": node_data.get('country'),
                        "reasons": reasons_list, "community": node_data.get('communityId')
                    }
            if record['r'] is not None:
                start_node_id, end_node_id = record['r'].start_node.get('id'), record['r'].end_node.get('id')
                if start_node_id and end_node_id:
                    edges.append({"from": start_node_id, "to": end_node_id})
                    if nodes_set.get(end_node_id) and nodes_set[end_node_id]['group'] in ['IPAddress', 'DeviceID']:
                        connection_counts[end_node_id] = connection_counts.get(end_node_id, 0) + 1
        for node_id, count in connection_counts.items():
            if node_id in nodes_set: nodes_set[node_id]['connection_count'] = count
        
        alert_threshold = 0.95
        high_risk_accounts = processed_data[processed_data['suspicion_score'] >= alert_threshold]
        alerts = []
        if not high_risk_accounts.empty:
            alerts = high_risk_accounts[['account_from', 'suspicion_score']].to_dict('records')
            for alert in alerts:
                alert['accountId'] = alert.pop('account_from')
        print(f"--- Generated {len(alerts)} alerts for high-risk accounts ---")
        
        print("--- Analysis Pipeline Finished Successfully ---")
        return jsonify({
            "nodes": list(nodes_set.values()), 
            "edges": edges,
            "alerts": alerts 
        })

    except Exception as e:
        print(f"🔥🔥🔥 An unexpected error occurred: {e}")
        traceback.print_exc()
        return jsonify({"error": f"An internal server error occurred: {e}"}), 500

@app.route('/api/case/<account_id>', methods=['GET'])
def get_case_details(account_id):
    try:
        query = "MATCH (a:Account {id: $account_id}) RETURN a.case_status AS status, a.case_notes AS notes"
        result = graph.run(query, account_id=account_id).data()
        if result:
            return jsonify({"status": result[0].get('status') or "New", "notes": result[0].get('notes') or []})
        return jsonify({"status": "New", "notes": []})
    except Exception as e:
        print(f"Error getting case details: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/case', methods=['POST'])
def update_case_details():
    try:
        data = request.json
        account_id = data.get('accountId')
        new_status = data.get('status')
        new_note = data.get('note')

        get_query = "MATCH (a:Account {id: $id}) RETURN a.case_notes AS notes"
        result = graph.run(get_query, id=account_id).data()
        existing_notes = result[0]['notes'] if result and result[0]['notes'] else []

        if new_note:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            existing_notes.append(f"[{timestamp}] {new_note}")

        update_query = "MATCH (a:Account {id: $id}) SET a.case_status = $status, a.case_notes = $notes RETURN a.case_status AS status, a.case_notes AS notes"
        updated_result = graph.run(update_query, id=account_id, status=new_status, notes=existing_notes).data()
        
        return jsonify(updated_result[0])
    except Exception as e:
        print(f"Error updating case: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/find-path', methods=['POST'])
def find_path():
    data = request.json
    source_id = data.get('source')
    target_id = data.get('target')

    if not source_id or not target_id:
        return jsonify({"error": "Source and target account IDs are required."}), 400

    print(f"Finding transaction path from {source_id} to {target_id}")
    
    query = """
    MATCH (source:Account {id: $source_id}), (target:Account {id: $target_id})
    CALL gds.bfs.stream('amlGraph', {
        sourceNode: source,
        targetNodes: [target]
    })
    YIELD path
    RETURN [node in nodes(path) | node.id] AS path_nodes
    """
    
    try:
        result = graph.run(query, source_id=source_id, target_id=target_id).data()
        
        if not result or not result[0]['path_nodes']:
            return jsonify({"nodes": [], "edges": []})
            
        path_nodes = result[0]['path_nodes']
        path_edges = [{"from": path_nodes[i], "to": path_nodes[i+1]} for i in range(len(path_nodes) - 1)]
        
        return jsonify({"nodes": path_nodes, "edges": path_edges})
    except Exception as e:
        print(f"Pathfinding Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
