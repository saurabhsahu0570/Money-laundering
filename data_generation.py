import pandas as pd
import random
from datetime import datetime, timedelta

def generate_curated_data():
    """
    Ek final, curated dataset generate karta hai jismein saaf graph ke liye kam nodes hote hain.
    Ismein money laundering ke specific patterns shaamil hain.
    """
    print("Generating final curated data for a clean graph...")
    transactions, now = [], datetime.now()
    
    # --- Normal Transactions ---
    normal_accounts = [f'ACC_N_{i}' for i in range(20)]
    for i in range(25):
        acc_from, acc_to = random.sample(normal_accounts, 2)
        transactions.append({
            'account_from': acc_from, 'account_to': acc_to, 'amount': round(random.uniform(100, 5000), 2),
            'timestamp': now - timedelta(days=random.randint(0, 6), hours=random.randint(0, 23)),
            'ip_address': f'115.98.10.{i}', 'device_id': f'DEV_N_{i}',
            'is_suspicious': 0
        })

    # --- Suspicious Patterns ---

    # Pattern 1: Smurfing (Kai chote deposits ek account mein)
    smurfing_mules = [f'MULE_SMURF_{i}' for i in range(5)]
    collector_acc = 'COLLECTOR_A'
    for mule in smurfing_mules:
        transactions.append({'account_from': mule, 'account_to': collector_acc, 'amount': random.randint(45000, 49000), 'timestamp': now - timedelta(hours=2), 'ip_address': '202.54.1.20', 'device_id': 'DEV_SUS_1', 'is_suspicious': 1})

    # Pattern 2: IP Hopping (Ek account, kai IPs, kam samay mein)
    ip_hopper_acc = 'ACC_HOPPER_01'
    for i in range(5):
        transactions.append({'account_from': ip_hopper_acc, 'account_to': f'PAYEE_{i}', 'amount': random.randint(100, 500), 'timestamp': now - timedelta(minutes=i*5), 'ip_address': f'103.21.244.{i}', 'device_id': 'DEV_SUS_2', 'is_suspicious': 1})

    # Pattern 3: Layering/Chain (Paisa A -> B -> C -> D)
    transactions.append({'account_from': 'LAYER_START_X', 'account_to': 'LAYER_MID_Y', 'amount': 200000, 'timestamp': now - timedelta(hours=1, minutes=30), 'ip_address': '8.8.8.8', 'device_id': 'DEV_LAYER_1', 'is_suspicious': 1})
    transactions.append({'account_from': 'LAYER_MID_Y', 'account_to': 'LAYER_END_Z', 'amount': 199500, 'timestamp': now - timedelta(hours=1, minutes=15), 'ip_address': '8.8.4.4', 'device_id': 'DEV_LAYER_2', 'is_suspicious': 1})


    df = pd.DataFrame(transactions)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    print("✅ Final curated data generated.")
    return df
