# train_model.py
import pandas as pd
import numpy as np
import joblib
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.metrics import roc_auc_score, accuracy_score, classification_report 
from imblearn.pipeline import Pipeline as ImbPipeline # Use compatible pipeline
from imblearn.over_sampling import SMOTE

def main():
    # 1. Load data
    df = pd.read_csv('Hypertension.csv')
    
    # Handle potential non-numeric values
    df = df.apply(pd.to_numeric, errors='coerce')

    # Define features and target
    # Using all features from the provided HTML dashboard
    features = ['male', 'age', 'currentSmoker', 'cigsPerDay', 'diabetes', 'Cholestrol', 'Systolic_BP', 'Diastolic_BP', 'BMI', 'heartRate', 'glucose']
    target = 'Hypertension'
    
    X = df[features]
    y = df[target].dropna() # Drop rows where target is NaN
    X = X.loc[y.index]     # Align features with non-NaN target

    # 2. Train-Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    # 3. Create a Preprocessing and Model Pipeline
    # Define numerical features for imputation and scaling
    numerical_features = features 
    
    # Create a preprocessor using ColumnTransformer
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', Pipeline(steps=[
                ('imputer', SimpleImputer(strategy='median')),
                ('scaler', StandardScaler())
            ]), numerical_features)
        ]
    )

    # 4. Create the final pipeline with SMOTE and Classifier
    # Imbalanced-learn's SMOTE is integrated into this pipeline
    pipeline = ImbPipeline(steps=[
        ('preprocessor', preprocessor),
        ('smote', SMOTE(random_state=42)),
        ('classifier', XGBClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
        ))
    ])

    # 5. Train the Pipeline
    pipeline.fit(X_train, y_train)

    # 6. Evaluate the model (optional)
    y_prob = pipeline.predict_proba(X_test)[:, 1]
    print(f"ROC AUC Score: {roc_auc_score(y_test, y_prob):.4f}")
    print(df.groupby('currentSmoker')[['age', 'Hypertension']].mean())
    # 7. Save the entire pipeline and feature names to disk
    joblib.dump({'pipeline': pipeline, 'features': features}, 'hypertension_model.joblib')
    print("Model and preprocessor saved to hypertension_model.joblib")

if __name__ == "__main__":
    main()
