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

def check_overtake_next_2_laps(driver_laps, all_laps, lap_number, current_position, current_tire_age) -> int:
    """
    Check if driver made a genuine on-track overtake in next 2 laps.
    Excludes position gains from cars ahead pitting or retiring.
    """
    future_laps = driver_laps[driver_laps['LapNumber'].isin([lap_number + 1, lap_number + 2])]
    
    if future_laps.empty:
        return 0
    
    next_pos = future_laps['Position'].min()
    
    # No position improvement
    if next_pos >= current_position:
        return 0  # This already catches driver pitting!
    
    # Get all cars that were directly ahead
    cars_ahead = all_laps[
        (all_laps['LapNumber'] == lap_number) & 
        (all_laps['Position'] < current_position) &
        (all_laps['Position'] >= next_pos)
    ]
    
    # Check each car that was ahead
    for _, car_ahead in cars_ahead.iterrows():
        driver_nr = car_ahead['DriverNumber']
        car_ahead_tire_age = car_ahead['TyreLife']
        
        car_future = all_laps[
            (all_laps['DriverNumber'] == driver_nr) &
            (all_laps['LapNumber'].isin([lap_number + 1, lap_number + 2]))
        ]
        
        # Car ahead RETIRED
        if car_future.empty:
            return 0
        
        # Car ahead PITTED
        if pd.notna(car_ahead_tire_age):
            future_ages = car_future['TyreLife'].dropna()
            if not future_ages.empty and (future_ages < car_ahead_tire_age).any():
                return 0
    
    # Genuine on-track overtake!
    return 1

def get_weather_at_lap(weather, lap) -> dict:
    """Get weather conditions at lap start time"""
    lap_time_ref = lap['LapStartTime']
    w = weather.iloc[(weather['Time'] - lap_time_ref).abs().argsort()[:1]].iloc[0]
    return {
        'air_temp': w['AirTemp'],
        'track_temp': w['TrackTemp'],
        'humidity': w['Humidity'],
        'rainfall': w['Rainfall']
    }

def get_event_schedule(year: int = datetime.datetime.now().year , n: int = 2) -> pd.DataFrame:
    """
    Get last [n] events of [year]
    In default settings, we will get last 3 events of the current year
    Returns a schedule object which holds information about n events
    """

    schedule = fastf1.get_event_schedule(year, include_testing=False)
    today = pd.Timestamp(datetime.date.today())

    # Now we filter for events in the past, because when using the current year (2025) we will also get future events!
    # At the same time we use tail to get the last n events
    return schedule[schedule['EventDate'] < today].tail(n)


def get_data_of_race(race) -> list[dict[str,any]]:
    """
    Extract information of each lap of each driver in the race session of [event]
    1. Get track specific info
    2. Get driver specific info
    3. Get lap specific info
    """
    race_data = []
    
    race.load()
    
    weather = race.weather_data
    
    all_laps = race.laps

    laps_by_number = {}
    for lap_num in range(1, race.total_laps + 1):
        laps_by_number[lap_num] = all_laps[all_laps['LapNumber'] == lap_num].sort_values('Position')

    # 1.
    track_name = race.event['EventName']

    for driver_nr in race.drivers:
        driver_laps = all_laps.pick_drivers(driver_nr)

        if driver_laps.empty:
            continue
        
        # 2.
        first_lap = driver_laps.iloc[0]
        driver = first_lap['Driver']  # 3-letter code
        team = first_lap['Team']
        
        for lap_number in range(1,race.total_laps+1):
            # We get the lap of the driver so we can check if he completed, if he DNFs he won t have anymore laps
            lap_row = driver_laps[driver_laps['LapNumber'] == lap_number]
            if lap_row.empty:
                continue
            
            # And here we turn it into a Series to easily access information of lap
            lap = lap_row.iloc[0]
            
            gap_to_ahead = get_gap_to_ahead(laps_by_number[lap_number], lap, lap_number)
            relative_pace = get_relative_pace(all_laps, driver_laps, lap_number)
            weather_data = get_weather_at_lap(weather, lap)
            drs_available = is_drs_available(gap_to_ahead, lap_number, lap, weather_data)
            
            overtake = check_overtake_next_2_laps(driver_laps, all_laps, lap_number, lap['Position'], lap['TyreLife'])
            
            race_data.append({
                'track': track_name,
                'lap': lap_number,
                'driver': driver,
                'team': team,
                'position': lap['Position'],
                'tire_compound': lap['Compound'],
                'tire_life': lap['TyreLife'],
                'lap_time': lap['LapTime'].total_seconds() if pd.notna(lap['LapTime']) else None,
                'gap_to_ahead': gap_to_ahead,
                'relative_pace': relative_pace,
                'drs_available': drs_available,
                'air_temp': weather_data['air_temp'],
                'track_temp': weather_data['track_temp'],
                'humidity': weather_data['humidity'],
                'rainfall': weather_data['rainfall'],
                'overtake_next_2_laps': overtake
            })


    return race_data




def main() -> None:
    """
    Main function to extract f1 data
    """

    dataset = []

    for event in get_event_schedule().itertuples():
        """
        1. Get the race session using event information
        2. Pass it to the get_data_of_race() function
        3. Add the return to our dataset
        """
        dataset.extend(get_data_of_race(fastf1.get_session(event.EventDate.year, event.RoundNumber, 'R')))

    if dataset:
        df = pd.DataFrame(dataset)
        df.to_csv("laps.csv",index=False)
    else:
        print("Data is empty")



if __name__ == "__main__":
    main()

