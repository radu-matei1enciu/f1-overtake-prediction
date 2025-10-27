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
    Enriched custom transformer for F1 feature engineering.
    Adds overtaking-context features for ML overtaking prediction.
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
        X = X.sort_values(['driver', 'lap']).reset_index(drop=True)
        X['cumulative_time'] = X.groupby('driver')['lap_time'].cumsum()

        # Baseline features from previous class
        X['gap_to_ahead'] = X.apply(lambda row: self._get_gap_to_ahead(X, row), axis=1)
        X['relative_pace'] = X.apply(lambda row: self._get_relative_pace(X, row), axis=1)
        X['drs_available'] = X.apply(lambda row: self._is_drs_available(row), axis=1)
        X = self._transform_status_code(X)

        # 1. Tire age group
        X['tire_age_group'] = X['tire_life'].apply(self._tire_age_group)

        # 2. Compound delta to car ahead
        X['compound_delta_ahead'] = X.apply(lambda row: self._compound_delta_ahead(X, row), axis=1)

        # 3. Pit strategy (undercut/overcut attempts)
        X['undercut_attempt'] = X.apply(lambda row: self._undercut_attempt(X, row), axis=1)

        # 4. DRS zone and DRS available
        X['likely_drs_zone'] = X['lap'].apply(self._likely_drs_zone)
        X['drs_zone_and_available'] = ((X['drs_available'] == 1) & (X['likely_drs_zone'] == 1)).astype(int)

        # 5. Ahead gap trend (change from previous lap)
        X['gap_trend'] = X.apply(lambda row: self._gap_trend(X, row), axis=1)

        # 6. Position gain in last 2 laps
        X['position_gain_2laps'] = X.apply(lambda row: self._position_gain(X, row, laps=2), axis=1)

        # 7. Teammate ahead
        X['teammate_ahead'] = X.apply(lambda row: self._teammate_ahead(X, row), axis=1)

        # 8. Yellow in vicinity
        X['yellow_nearby'] = X.apply(lambda row: self._yellow_nearby(X, row), axis=1)

        # 9. Stint type
        X['stint_type'] = X.apply(lambda row: self._stint_type(row), axis=1)

        # 10. Field density nearby
        X['field_density_nearby'] = X.apply(lambda row: self._field_density_nearby(X, row), axis=1)

        # 11. Undercut overtake window
        X['undercut_opportunity'] = X.apply(lambda row: self._undercut_opportunity(X, row), axis=1)

        # 12. Delta to race leader
        X['delta_to_lead'] = X.apply(lambda row: self._delta_to_lead(X, row), axis=1)

        # 13. Stint length vs compound median
        X['stint_vs_field_median'] = X.apply(lambda row: self._stint_vs_field_median(X, row), axis=1)

        # 14. Lap phase
        X['lap_phase'] = self._lap_phase(X)

        # Drop intermediate feature
        X = X.drop(columns=['cumulative_time'], errors='ignore')


        engineered_features = [
            'gap_to_ahead', 'relative_pace', 'drs_available',
            'tire_age_group', 'compound_delta_ahead', 'undercut_attempt',
            'likely_drs_zone', 'drs_zone_and_available', 'gap_trend',
            'position_gain_2laps', 'teammate_ahead', 'yellow_nearby',
            'stint_type', 'field_density_nearby', 'undercut_opportunity',
            'delta_to_lead', 'stint_vs_field_median', 'lap_phase',
            'is_track_clear', 'is_yellow_flag', 'is_safety_car', 'is_red_flag', 'is_vsc'
        ]

        for feature in engineered_features:
            if feature in X.columns:
                # Fill NaN with appropriate defaults
                if X[feature].dtype in ['object', 'category']:
                    X[feature] = X[feature].fillna('unknown')  # Categorical features
                else:
                    X[feature] = X[feature].fillna(0)  # Numerical features

        return X

    # --- Feature helpers ---

    def _tire_age_group(self, tire_life):
        if pd.isna(tire_life): return "unknown"
        if tire_life <= 2: return "new"
        if tire_life <= 8: return "fresh"
        if tire_life <= 18: return "average"
        return "very worn"

    def _compound_order(self, compound):
        # Relative performance rank: softer is "higher"
        table = {'SOFT': 3, 'MEDIUM': 2, 'HARD': 1, 'INTERMEDIATE': 0, 'WET': -1}
        return table.get(str(compound).upper(), 0)

    def _compound_delta_ahead(self, X, row):
        position = row['position']
        lap_num = row['lap']
        if position == 1: return 0
        mask_ahead = (X['lap'] == lap_num) & (X['position'] == position - 1)
        ahead = X.loc[mask_ahead]
        if ahead.empty or 'tire_compound' not in row or 'tire_compound' not in ahead.iloc[0]: return 0
        val = self._compound_order(row['tire_compound']) - self._compound_order(ahead.iloc[0]['tire_compound'])
        return val

    def _undercut_attempt(self, X, row):
        # Check if this driver pitted in last lap, but car ahead did not
        position = row['position']
        lap = row['lap']
        driver = row['driver']
        if position == 1 or lap < 2: return 0
        prev_row = X.loc[(X['driver'] == driver) & (X['lap'] == lap - 1)]
        mask_ahead = (X['lap'] == lap) & (X['position'] == position - 1)
        ahead = X.loc[mask_ahead]
        if prev_row.empty or ahead.empty: return 0
        # "fresh tire" signals a pit stop; only apply undercut logic for dry track
        if row.get('fresh_tire', False) and not ahead.iloc[0].get('fresh_tire', False):
            return 1
        return 0

    def _likely_drs_zone(self, lap):
        # Placeholder - DRS zones should use detailed track map if available
        if lap > 2: return 1
        return 0

    def _gap_trend(self, X, row):
        driver = row['driver']
        lap = row['lap']
        if lap < 2: return 0.0
        prev = X.loc[(X['driver'] == driver) & (X['lap'] == lap - 1)]
        if prev.empty: return 0.0
        return row.get('gap_to_ahead', 0.0) - prev.iloc[0].get('gap_to_ahead', 0.0)

    def _position_gain(self, X, row, laps=2):
        driver = row['driver']
        lap = row['lap']
        old = X.loc[(X['driver'] == driver) & (X['lap'] == lap - laps)]
        if old.empty: return 0
        return old.iloc[0]['position'] - row['position']

    def _teammate_ahead(self, X, row):
        position = row['position']
        lap = row['lap']
        team = row['team']
        if position == 1: return 0
        ahead = X.loc[(X['lap'] == lap) & (X['position'] == position - 1)]
        if not ahead.empty and ahead.iloc[0]['team'] == team:
            return 1
        return 0

    def _yellow_nearby(self, X, row):
        lap = row['lap']
        pos = row['position']
        # Naive: check yellow flags on this lap or +/-1 position
        mask = (X['lap'] == lap) & (X['position'].isin([pos, pos - 1, pos + 1]))
        subset = X.loc[mask]
        return int(subset['track_status'].str.contains('2', na=False).any()) if 'track_status' in subset.columns else 0

    def _stint_type(self, row):
        # Simple logic: first stint, later stints
        stint = row.get('stint', 1)
        if stint == 1: return "opening"
        if stint == 2: return "middle"
        return "ending"

    def _field_density_nearby(self, X, row):
        lap = row['lap']
        cum_time = row.get('cumulative_time', None)
        if cum_time is None or pd.isna(cum_time): return 0
        lap_mask = X['lap'] == lap
        nearby = X[lap_mask]
        diffs = abs(nearby['cumulative_time'] - cum_time)
        # exclude self (diff == 0)
        count = (diffs[(diffs > 0) & (diffs < 2.0)].count())  # within 2 seconds
        return count

    def _undercut_opportunity(self, X, row):
        # Opportunity if gap to ahead is between 1 and 2.5 sec and tire is not fresher
        gap = row.get('gap_to_ahead', None)
        position = row['position']
        lap = row['lap']
        if gap is None or position == 1: return 0
        mask_ahead = (X['lap'] == lap) & (X['position'] == position - 1)
        ahead = X.loc[mask_ahead]
        if ahead.empty: return 0
        my_life = row.get('tire_life', 0)
        ahead_life = ahead.iloc[0].get('tire_life', 0)
        return int(1.0 <= gap < 2.5 and my_life >= ahead_life)

    def _delta_to_lead(self, X, row):
        lap = row['lap']
        cum_time = row.get('cumulative_time', None)
        if cum_time is None or pd.isna(cum_time): return 0.0
        lead = X.loc[(X['lap'] == lap) & (X['position'] == 1)]
        if lead.empty: return 0.0
        return cum_time - lead.iloc[0]['cumulative_time']

    def _stint_vs_field_median(self, X, row):
        lap = row['lap']
        compound = row.get('tire_compound', None)
        mask = (X['lap'] == lap) & (X['tire_compound'] == compound)
        tire_life = row.get('tire_life', None)
        median_life = X.loc[mask]['tire_life'].median() if not X.loc[mask].empty else tire_life
        if pd.isna(median_life) or pd.isna(tire_life): return 0
        return tire_life - median_life

    def _lap_phase(self, X):
        # Assign lap thirds: 'early', 'mid', 'late'
        min_lap = X['lap'].min()
        max_lap = X['lap'].max()
        cut1 = min_lap + (max_lap - min_lap) // 3
        cut2 = min_lap + 2 * (max_lap - min_lap) // 3
        return X['lap'].apply(lambda l: "early" if l <= cut1 else "mid" if l <= cut2 else "late")

    # --- Keep old features for completeness ---
    def _get_gap_to_ahead(self, X, row):
        position = row['position']
        lap_number = row['lap']
        if position == 1:
            return 0.0
        mask = (X['lap'] == lap_number) & (X['position'] == position - 1)
        ahead_rows = X.loc[mask]
        if not ahead_rows.empty:
            current_cumtime = row.get('cumulative_time', 0.0)
            ahead_cumtime = ahead_rows.iloc[0].get('cumulative_time', 0.0)
            if pd.notna(current_cumtime) and pd.notna(ahead_cumtime):
                gap = float(current_cumtime - ahead_cumtime)
                return abs(gap)
        return 0.0

    def _get_relative_pace(self, X, row):
        driver = row['driver']
        lap_number = row['lap']
        mask_driver = (X['driver'] == driver) & (X['lap'] >= lap_number - 2) & (X['lap'] <= lap_number)
        driver_laps = X.loc[mask_driver].copy()
        if driver_laps.empty:
            return 0.0
        clean_mask = pd.Series([True] * len(driver_laps), index=driver_laps.index)
        if 'pit_out_time' in driver_laps.columns:
            clean_mask = clean_mask & driver_laps['pit_out_time'].isna()
        if 'pit_in_time' in driver_laps.columns:
            clean_mask = clean_mask & driver_laps['pit_in_time'].isna()
        if 'track_status' in driver_laps.columns:
            clean_mask = clean_mask & (driver_laps['track_status'] == '1')
        driver_laps_clean = driver_laps.loc[clean_mask]
        if driver_laps_clean.empty or 'lap_time' not in driver_laps_clean.columns:
            return 0.0
        if pd.api.types.is_timedelta64_dtype(driver_laps_clean['lap_time']):
            driver_avg = driver_laps_clean['lap_time'].dt.total_seconds().mean()
        else:
            driver_avg = driver_laps_clean['lap_time'].mean()
        mask_field = (X['lap'] >= lap_number - 2) & (X['lap'] <= lap_number)
        field_laps = X.loc[mask_field].copy()
        if field_laps.empty:
            return 0.0
        field_clean_mask = pd.Series([True] * len(field_laps), index=field_laps.index)
        if 'pit_out_time' in field_laps.columns:
            field_clean_mask = field_clean_mask & field_laps['pit_out_time'].isna()
        if 'pit_in_time' in field_laps.columns:
            field_clean_mask = field_clean_mask & field_laps['pit_in_time'].isna()
        if 'track_status' in field_laps.columns:
            field_clean_mask = field_clean_mask & (field_laps['track_status'] == '1')
        field_laps_clean = field_laps.loc[field_clean_mask]
        if field_laps_clean.empty or 'lap_time' not in field_laps_clean.columns:
            return 0.0
        if pd.api.types.is_timedelta64_dtype(field_laps_clean['lap_time']):
            field_avg = field_laps_clean['lap_time'].dt.total_seconds().mean()
        else:
            field_avg = field_laps_clean['lap_time'].mean()
        if pd.notna(driver_avg) and pd.notna(field_avg):
            return driver_avg - field_avg
        return 0.0

    def _is_drs_available(self, row):
        lap_number = row['lap']
        gap_to_ahead = row.get('gap_to_ahead', None)
        track_status = str(row.get('track_status', '1'))
        rainfall = row.get('rainfall', False)
        if lap_number <= 2:
            return 0
        if gap_to_ahead is None or gap_to_ahead >= 1.0:
            return 0
        if '4' in track_status or '6' in track_status:
            return 0
        if rainfall:
            return 0
        return 1

    def _transform_status_code(self, X):
        if 'track_status' in X.columns:
            X['track_status'] = X['track_status'].astype(str)
            X['is_track_clear'] = (X['track_status'] == '1').astype(int)
            X['is_yellow_flag'] = X['track_status'].str.contains('2', na=False).astype(int)
            X['is_safety_car'] = X['track_status'].str.contains('4', na=False).astype(int)
            X['is_red_flag'] = X['track_status'].str.contains('5', na=False).astype(int)
            X['is_vsc'] = X['track_status'].str.contains('6', na=False).astype(int)
            X = X.drop(columns=['track_status'], errors='ignore')
        return X

