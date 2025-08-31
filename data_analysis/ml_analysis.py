import pandas as pd
import numpy as np # <-- Make sure numpy is imported
import shap
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import MinMaxScaler

def train_and_predict_scores(df):
    """
    Trains an ML model using log-transformed amounts for accurate feature importance
    and uses SHAP to generate explainable reasons.
    """
    print("🤖 Starting Final Advanced ML analysis with Log Transformation...")

    # --- 1. Feature Engineering with Log Transformation ---
    # Log transform the 'amount' to handle large value differences
    df['amount_log'] = np.log1p(df['amount'])

    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['sender_transaction_count'] = df.groupby('account_from')['account_from'].transform('count')
    df['receiver_transaction_count'] = df.groupby('account_to')['account_to'].transform('count')

    # Use the new 'amount_log' feature instead of raw 'amount'
    features = ['amount_log', 'hour', 'day_of_week', 'sender_transaction_count', 'receiver_transaction_count']
    X = df[features]
    y = df['is_suspicious']
    
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    X_scaled_df = pd.DataFrame(X_scaled, columns=features)

    # --- 2. Model Training ---
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)
    model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced', n_jobs=-1)
    print("Training the model...")
    model.fit(X_train, y_train)

    # --- 3. Prediction ---
    print("Predicting suspicion scores...")
    predicted_scores = model.predict_proba(X_scaled)[:, 1]
    df['ml_suspicion_score'] = 0.1 + (predicted_scores * 0.9)

    # --- 4. Explainable AI (XAI) with SHAP ---
    print("Generating explanations with SHAP...")
    explainer = shap.TreeExplainer(model)
    explanation = explainer(X_scaled_df)
    shap_values_suspicious = explanation.values[:, :, 1]
    
    ml_reasons = []
    for row_values in shap_values_suspicious:
        feature_impacts = {name: val for name, val in zip(features, row_values)}
        sorted_features = sorted(feature_impacts.items(), key=lambda item: item[1], reverse=True)
        reasons = []
        for feature, value in sorted_features[:2]:
            if value > 0.01:
                # Clean up the reason text for better display
                reason_text = feature.replace('_log', '').replace('_', ' ').title() # <-- Yahan `_log` ko hataya gaya hai
                reasons.append(f"High '{reason_text}'")
                
        ml_reasons.append(reasons if reasons else ["Normal Activity"])
        
    df['ml_reasons'] = ml_reasons

    print("✅ Final Advanced ML analysis complete.")
    return df