# F1 Overtaking Prediction

## Before running the notebooks : 

All notebooks have been tested using python 3.13

Install the dependencies with this command : pip install -r requirements.txt

## Overview
A machine learning lifecycle to predict Formula 1 overtaking events within the next 2 laps using race telemetry, tire strategy, and environmental data from the FastF1 API.

## Problem Statement
Predicting rare overtaking events in F1 races by analyzing driver performance, tire degradation, DRS availability, and track conditions to support race strategy. 


## ML Lifecycle
### 1. Data Collection
Source: FastF1 API.
Features extracted:

Performance: lap times, sector times (s1, s2, s3), speed traps

Tire data: compound, age, stint, fresh tire indicator

Weather: air/track temperature, humidity, wind speed/direction, rainfall

Track conditions: yellow flags, safety car, VSC, red flag, track status

Race context: position, lap number, driver, team

### 2. Data Preparation
Train/Val/Test split: 60/20/20 by complete races (prevents data leakage)
Reasoning: Features like gap_to_ahead and relative_pace require full race context

### 3. Exploratory Data Analysis

The Exploratory Data Analysis includes detailed charts, findings and conclusions about these sections : 

Data Quality Checks

Missing Values Analysis

Target Variable Analysis

Tire Strategy Analysis

Performance Metrics Analysis

Weather and Track Conditions Analysis

Team and Driver Analysis

Correlation Analysis

Outlier Detections and Analysis

### 4. Feature Engineering
Custom transformers (F1SimpleImputer, F1FeatureCreator):
 
Imputation: Driver-specific median for missing telemetry (preserves performance differences)

Created features:

gap_to_ahead: Time gap to car ahead (seconds)

relative_pace: Driver's 3-lap average pace vs. field

drs_available: DRS zone activation flag 

tire_age_group: Categorical tire wear (new/fresh/average/very worn)

compound_delta_ahead: Tire advantage vs. car ahead

gap_trend: Lap-to-lap gap change (closing in vs. falling behind)

position_gain_2laps: Recent overtaking momentum

field_density_nearby: Traffic indicator (cars within 2 seconds)

Track status flags: is_track_clear, is_yellow_flag, is_safety_car, is_vsc

Strategic indicators: undercut_attempt, teammate_ahead, stint_type, lap_phase

### 5. Feature Transformation
Numerical (25): Pass-through for tree models (no scaling needed)

Ordinal: Tire compound (SOFT → MEDIUM → HARD → INTERMEDIATE → WET)

Boolean (15): Pass-through (already 0/1)

### 6. Feature Selection
Variance Threshold (0.01): Removed 4 low-variance features (rainfall, is_red_flag, yellow_nearby, undercut_opportunity)

Mutual Information: relative_pace strongest predictor (MI = 0.0695)

RFECV (Random Forest): Selected 10 optimal features (F1 = 0.2518)
Selected: lap, lap_time, s1, s2, s3, gap_to_ahead, relative_pace, gap_trend, delta_to_lead, driver

### 7. Pipeline Design
Scikit-learn Pipeline:

Imputer → Feature Creator → Transformation → Variance Filter → RFECV 

Serialization: preprocessing_pipeline.pkl saved for model training

### 8. Model Training & Evaluation
Models implemented and compared:

Random Forest Classifier - Ensemble tree-based model with undersampling

Logistic Regression - Linear baseline model with multiple solver configurations

Gradient Boosting Classifier - Sequential ensemble learning

K-Nearest Neighbors (KNN) - Instance-based learning algorithm

XGBoost - Gradient boosting with class weighting 

All models were tuned using GridSearchCV or RandomizedSearchCV with stratified cross-validation and evaluated on various validation metrics.

#### Key Results:

We selected Logistic Regression as the final model, as it was the best of the poor choices we had. Logistic Regression demonstrated the highest recall among the tested models, meaning it is better at identifying laps where overtakes are likely to occur. This still provides the value of highlighting when battles are likely to occur - battles don't necessarily have a positive outcome, but are closely related to overtaking. Additionally, Logistic Regression is highly interpretable, making it possible to understand which features (e.g., tire compound, speed trap performance, lap phase) contribute most to overtaking likelihood, which is useful for communicating insights to non-technical users.

Selected Model: Logistic Regression 

Test Performance: F1=0.252, Precision=0.145, Recall=0.953, Accuracy=0.214

Our model does not achieve accurate overtake prediction in the conventional sense. The low precision, accuracy, and discriminative metrics confirm what we suspected: publicly available race data lacks the granular signals needed to cleanly distinguish overtaking events from routine racing laps. In practical terms, the model's predictive value for binary overtake classification is minimal - comparable to random chance.


However, the model demonstrates consistently high recall, which reveals an important insight. It successfully identifies laps characterized by overtaking potential and competitive engagement - situations where drivers are closing gaps, leveraging tire advantages, or experiencing significant pace differentials. Rather than predicting overtakes definitively, the model highlights moments of racing intensity and competitive opportunity.

