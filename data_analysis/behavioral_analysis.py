import pandas as pd
from datetime import time

def get_rule_based_reasons(df):
    """
    Analyzes transaction data for patterns and returns a dataframe with a 'reasons' column.
    This function NO LONGER calculates scores.
    """
    print("Analyzing data for rule-based reasons...")
    
    all_reasons = {}

    # Process each account's transaction history
    for account in pd.concat([df['account_from'], df['account_to']]).unique():
        reasons = []
        
        sent_transactions = df[df['account_from'] == account].sort_values('timestamp')
        received_transactions = df[df['account_to'] == account].sort_values('timestamp')

        # --- Pattern Detection Logic for Reasons ---
        
        # 1. High Velocity (Rapid Fund Movement)
        if not received_transactions.empty and not sent_transactions.empty:
            time_diff = (sent_transactions['timestamp'].iloc[0] - received_transactions['timestamp'].iloc[-1]).total_seconds()
            if 0 < time_diff < 3600:
                reasons.append("High Velocity (Rapid Fund Movement)")

        # 2. Sudden Large Deposit (Sleeper Account)
        if len(received_transactions) > 1:
            avg_amount = received_transactions['amount'].iloc[:-1].mean()
            last_amount = received_transactions['amount'].iloc[-1]
            if last_amount > avg_amount * 10 and last_amount > 100000:
                reasons.append("Sudden Large Deposit (Sleeper)")

        # ... (other pattern checks remain the same, just adding to the 'reasons' list) ...

        # 3. Frequent Location Change
        if len(sent_transactions['country'].unique()) > 2:
            reasons.append("Frequent Location Change")

        # 4. Rapid IP Address Change (IP Hopping)
        if len(sent_transactions['ip_address'].unique()) > 2:
            time_diff_ip = (sent_transactions['timestamp'].iloc[-1] - sent_transactions['timestamp'].iloc[0]).total_seconds() / 3600
            if 0 < time_diff_ip < 1:
                reasons.append("Rapid IP Hopping")
        
        # 5. Transaction Structuring
        if not sent_transactions.empty and any(48000 < sent_transactions['amount']) and any(sent_transactions['amount'] < 50000):
            reasons.append("Structuring (Near Reporting Threshold)")
            
        # 6. Smurfing Detection
        if len(received_transactions) > 5:
            time_diff_received = (received_transactions['timestamp'].iloc[-1] - received_transactions['timestamp'].iloc[0]).total_seconds() / 3600
            if 0 < time_diff_received < 24:
                reasons.append("Smurfing (Multiple Small Deposits)")

        # 7. Unusual Night-time Activity
        if not sent_transactions.empty:
            for t in sent_transactions['timestamp']:
                if time(2, 0) <= t.time() <= time(5, 0):
                    reasons.append("Unusual Night-time Activity")
                    break
                    
        # 8. U-Turn Transaction
        if not received_transactions.empty and not sent_transactions.empty:
            for _, rx in received_transactions.iterrows():
                for _, sx in sent_transactions.iterrows():
                    if rx['account_from'] == sx['account_to'] and 0 < (sx['timestamp'] - rx['timestamp']).total_seconds() < 1800:
                        reasons.append("U-Turn Transaction")
                        break
        
        all_reasons[account] = reasons if reasons else ["Normal Activity"]

    # Add only the reasons column to the dataframe
    df['reasons'] = df['account_from'].map(all_reasons)
    df['reasons'] = df['reasons'].apply(lambda x: x if isinstance(x, list) else ["Normal Activity"])

    print("✅ Rule-based reasons analysis complete.")
    return df