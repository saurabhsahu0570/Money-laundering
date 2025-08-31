from py2neo import Node, Relationship
from database import graph

def build_graph_from_data(df):
    """Builds a graph in Neo4j from a pandas DataFrame."""
    if not graph:
        print("🔥 Database connection not available.")
        return

    print("Building graph network in Neo4j...")
    tx = graph.begin()

    for _, row in df.iterrows():
        account_from_id = str(row['account_from'])
        account_to_id = str(row['account_to'])
        ip_id = str(row['ip_address'])
        device_id = str(row['device_id'])
        suspicion_score = float(row['suspicion_score'])
        city = str(row.get('city', 'Unknown'))
        country = str(row.get('country', 'Unknown'))
        amount = float(row['amount'])
        reason = str(row.get('reason', 'N/A'))

        account_from = Node("Account", id=account_from_id, suspicion_score=suspicion_score, city=city, country=country, reason=reason)
        account_to = Node("Account", id=account_to_id)
        ip_node = Node("IPAddress", id=ip_id, city=city, country=country)
        device_node = Node("DeviceID", id=device_id)

        tx.merge(account_from, "Account", "id")
        tx.merge(account_to, "Account", "id")
        tx.merge(ip_node, "IPAddress", "id")
        tx.merge(device_node, "DeviceID", "id")
        
        tx.create(Relationship(account_from, "SENT_MONEY_TO", account_to, amount=amount))
        tx.create(Relationship(account_from, "USED_IP", ip_node))
        tx.create(Relationship(account_from, "USED_DEVICE", device_node))

    graph.commit(tx)
    print("✅ Graph network built successfully.")