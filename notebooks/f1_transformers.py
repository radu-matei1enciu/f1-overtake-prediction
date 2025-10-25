import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

class F1SimpleImputer(BaseEstimator, TransformerMixin):
    """
    Simple per-driver median imputation for F1 performance data.
    Sufficient for low missing percentages (<5%).
    """
    
    def __init__(self):
        self.driver_medians_ = {}
        self.global_medians_ = {}
    
    def fit(self, X, y=None):
        """Learn per-driver medians from training data."""
        X = pd.DataFrame(X)
        
        # Performance columns with missing values
        perf_cols = ['lap_time', 's1', 's2', 's3', 
                     'speed_i1', 'speed_i2', 'speed_fl', 'speed_st']
        
        for col in perf_cols:
            if col in X.columns:
                # Per-driver median
                self.driver_medians_[col] = X.groupby('driver')[col].median().to_dict()
                
                # Global fallback
                self.global_medians_[col] = X[col].median()
        
        return self
    
    def transform(self, X):
        """Apply per-driver medians."""
        X = pd.DataFrame(X).copy()
        
        for col in self.driver_medians_.keys():
            if col in X.columns:
                # Fill with driver's median, fallback to global
                X[col] = X.apply(
                    lambda row: self.driver_medians_[col].get(
                        row['driver'], 
                        self.global_medians_[col]
                    ) if pd.isna(row[col]) else row[col],
                    axis=1
                )
        
        return X

class F1FeatureCreator(BaseEstimator, TransformerMixin):
    """
    Custom transformer to create F1-specific features after imputation.
    Creates: gap_to_ahead, relative_pace, drs_available, and track_status flags.
    """
    
    def __init__(self):
        pass
    
    def fit(self, X, y=None):
        """No fitting required for feature creation."""
        return self
    
    def transform(self, X):
        """Apply all feature creation functions to the imputed data."""
        X = pd.DataFrame(X).copy()
        X = X.reset_index(drop=True)
        
        if 'track_status' in X.columns:
            X['track_status'] = X['track_status'].astype(str)
        
        # Calculate cumulative race time for each driver (intermediate feature)
        X = X.sort_values(['driver', 'lap']).reset_index(drop=True)
        X['cumulative_time'] = X.groupby('driver')['lap_time'].cumsum()
        
        # 1. Create gap_to_ahead feature
        X['gap_to_ahead'] = X.apply(
            lambda row: self._get_gap_to_ahead(X, row), 
            axis=1
        )
        
        # 2. Create relative_pace feature
        X['relative_pace'] = X.apply(
            lambda row: self._get_relative_pace(X, row), 
            axis=1
        )
        
        # 3. Create drs_available feature
        X['drs_available'] = X.apply(
            lambda row: self._is_drs_available(row), 
            axis=1
        )
        
        # 4. Transform track_status codes into binary flags
        X = self._transform_status_code(X)
        
        # Drop intermediate feature
        X = X.drop(columns=['cumulative_time'], errors='ignore')
        
        return X
    
    def _get_gap_to_ahead(self, X, row):
        """Calculate gap in seconds to the car ahead using cumulative time."""
        position = row['position']
        lap_number = row['lap']
        
        if position == 1:
            return 0.0
        
        # Get the car ahead (same lap, position - 1)
        mask = (X['lap'] == lap_number) & (X['position'] == position - 1)
        ahead_rows = X.loc[mask]
        
        if not ahead_rows.empty:
            current_cumtime = row.get('cumulative_time', 0.0)
            ahead_cumtime = ahead_rows.iloc[0].get('cumulative_time', 0.0)
            
            if pd.notna(current_cumtime) and pd.notna(ahead_cumtime):
                gap = float(current_cumtime - ahead_cumtime)
                return abs(gap)  # Return absolute value (positive gap)
        
        return 0.0
    
    def _get_relative_pace(self, X, row):
        """Calculate driver's average pace vs field average over last 3 laps."""
        driver = row['driver']
        lap_number = row['lap']
        
        # Get recent laps for this driver
        mask_driver = (X['driver'] == driver) & (X['lap'] >= lap_number - 2) & (X['lap'] <= lap_number)
        driver_laps = X.loc[mask_driver].copy()
        
        if driver_laps.empty:
            return None
        
        # Build filter mask
        clean_mask = pd.Series([True] * len(driver_laps), index=driver_laps.index)
        
        if 'pit_out_time' in driver_laps.columns:
            clean_mask = clean_mask & driver_laps['pit_out_time'].isna()
        if 'pit_in_time' in driver_laps.columns:
            clean_mask = clean_mask & driver_laps['pit_in_time'].isna()
        if 'track_status' in driver_laps.columns:
            clean_mask = clean_mask & (driver_laps['track_status'] == '1')
        
        driver_laps_clean = driver_laps.loc[clean_mask]
        
        if driver_laps_clean.empty or 'lap_time' not in driver_laps_clean.columns:
            return None
            
        if pd.api.types.is_timedelta64_dtype(driver_laps_clean['lap_time']):
            driver_avg = driver_laps_clean['lap_time'].dt.total_seconds().mean()
        else:
            driver_avg = driver_laps_clean['lap_time'].mean()
        
        # Get recent laps for entire field
        mask_field = (X['lap'] >= lap_number - 2) & (X['lap'] <= lap_number)
        field_laps = X.loc[mask_field].copy()
        
        if field_laps.empty:
            return None
        
        # Build filter mask for field
        field_clean_mask = pd.Series([True] * len(field_laps), index=field_laps.index)
        
        if 'pit_out_time' in field_laps.columns:
            field_clean_mask = field_clean_mask & field_laps['pit_out_time'].isna()
        if 'pit_in_time' in field_laps.columns:
            field_clean_mask = field_clean_mask & field_laps['pit_in_time'].isna()
        if 'track_status' in field_laps.columns:
            field_clean_mask = field_clean_mask & (field_laps['track_status'] == '1')
        
        field_laps_clean = field_laps.loc[field_clean_mask]
        
        if field_laps_clean.empty or 'lap_time' not in field_laps_clean.columns:
            return None
            
        if pd.api.types.is_timedelta64_dtype(field_laps_clean['lap_time']):
            field_avg = field_laps_clean['lap_time'].dt.total_seconds().mean()
        else:
            field_avg = field_laps_clean['lap_time'].mean()
        
        if pd.notna(driver_avg) and pd.notna(field_avg):
            return driver_avg - field_avg
        
        return None
    
    def _is_drs_available(self, row):
        """Check if DRS is available for this lap."""
        lap_number = row['lap']
        gap_to_ahead = row.get('gap_to_ahead', None)
        track_status = str(row.get('track_status', '1'))
        rainfall = row.get('rainfall', False)
        
        # DRS not available in first 2 laps
        if lap_number <= 2:
            return 0
        
        # No DRS if gap is None or >= 1 second
        if gap_to_ahead is None or gap_to_ahead >= 1.0:
            return 0
        
        # Check for Safety Car / Virtual Safety Car
        if '4' in track_status or '6' in track_status:
            return 0
        
        # Check if it's raining
        if rainfall:
            return 0
        
        return 1
    
    def _transform_status_code(self, X):
        """Transform track_status codes into binary flag features."""
        if 'track_status' in X.columns:
            X['track_status'] = X['track_status'].astype(str)
            
            X['is_track_clear'] = (X['track_status'] == '1').astype(int)
            X['is_yellow_flag'] = X['track_status'].str.contains('2', na=False).astype(int)
            X['is_safety_car'] = X['track_status'].str.contains('4', na=False).astype(int)
            X['is_red_flag'] = X['track_status'].str.contains('5', na=False).astype(int)
            X['is_vsc'] = X['track_status'].str.contains('6', na=False).astype(int)
            
            X = X.drop(columns=['track_status'], errors='ignore')
        
        return X

