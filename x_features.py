import fastf1
import pandas as pd
import datetime

def get_gap_to_ahead(lap_all_sorted, lap, lap_number) -> float:
    """Calculate gap in seconds to the car ahead"""
    position = lap['Position']
    
    # Leader has no car ahead
    if position == 1:
        return None
    
    ahead_row = lap_all_sorted[lap_all_sorted['Position'] == position - 1]
    
    if not ahead_row.empty and pd.notna(lap['Time']) and pd.notna(ahead_row.iloc[0]['Time']):
        return (lap['Time'] - ahead_row.iloc[0]['Time']).total_seconds()
    return None

def get_relative_pace(all_laps, driver_laps, lap_number) -> float:
    """Calculate driver's average pace vs field average over last 3 laps (excluding outliers)"""
    recent_laps = driver_laps[(driver_laps['LapNumber'] >= lap_number - 2) & (driver_laps['LapNumber'] <= lap_number)]
    
    # Filter out pit stop laps and track status issues for driver
    recent_laps_clean = recent_laps[
        (recent_laps['PitOutTime'].isna()) &  # Not a pit out lap
        (recent_laps['PitInTime'].isna()) &   # Not a pit in lap
        (recent_laps['TrackStatus'] == '1')    # Green flag conditions
    ]
    driver_avg = recent_laps_clean['LapTime'].dt.total_seconds().mean()
    
    # Same for field
    field_laps = all_laps[(all_laps['LapNumber'] >= lap_number - 2) & (all_laps['LapNumber'] <= lap_number)]
    field_laps_clean = field_laps[
        (field_laps['PitOutTime'].isna()) &
        (field_laps['PitInTime'].isna()) &
        (field_laps['TrackStatus'] == '1')
    ]
    field_avg = field_laps_clean['LapTime'].dt.total_seconds().mean()
    
    if pd.notna(driver_avg) and pd.notna(field_avg):
        return driver_avg - field_avg
    return None

def is_drs_available(gap_to_ahead, lap_number, lap, weather_data) -> int:
    """
    Check if DRS is available for this lap
    - DRS enabled from lap 3 onwards
    - Gap < 1 second at detection point
    - Not under Safety Car/VSC
    - Not in wet conditions (rainfall detected)
    """
    # DRS not available in first 2 laps
    if lap_number <= 2:
        return 0
    
    # No DRS if gap is None or >= 1 second
    if gap_to_ahead is None or gap_to_ahead >= 1.0:
        return 0
    
    # Check for Safety Car / Virtual Safety Car
    track_status = lap.get('TrackStatus', '1')
    if track_status in ['4', '6']:
        return 0
    
    # Check if it's raining (Race Control disables DRS when wet)
    if weather_data['rainfall']:  # True if raining
        return 0
    
    return 1

