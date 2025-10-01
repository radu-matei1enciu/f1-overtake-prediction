import fastf1
import pandas as pd
import datetime

def check_overtake_next_2_laps(driver_laps, all_laps, lap_number, current_position) -> int:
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
        'rainfall': w['Rainfall'],
        'wind_speed': w['WindSpeed'],
        'wind_direction': w['WindDirection'],
    }

def get_event_schedule(year: int = datetime.datetime.now().year , n: int = 2) -> pd.DataFrame:
    """
    Get last [n] events of [year]
    In default settings, we will get last 2 events of the current year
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
        
        for _, lap in driver_laps.iterrows():
            # 3.
            lap_number = lap['LapNumber']
            weather_data = get_weather_at_lap(weather, lap)
            overtake = check_overtake_next_2_laps(driver_laps, all_laps, lap_number, lap['Position'])
            
            race_data.append({
                'track': track_name,
                'lap': lap_number,
                'driver': driver,
                'team': team,
                'position': lap['Position'],
                'tire_compound': lap['Compound'],
                'tire_life': lap['TyreLife'],
                'fresh_tire': lap['FreshTyre'],
                'lap_time': lap['LapTime'].total_seconds() if pd.notna(lap['LapTime']) else None,
                'stint': lap['Stint'],
                's1': lap['Sector1Time'].total_seconds(),
                's2': lap['Sector2Time'].total_seconds(),
                's3': lap['Sector3Time'].total_seconds(),
                'speed_i1': lap['SpeedI1'],
                'speed_i2': lap['SpeedI2'],  
                'speed_fl': lap['SpeedFL'],
                'speed_st': lap['SpeedST'],
                'track_status': lap['TrackStatus'],
                'air_temp': weather_data['air_temp'],
                'track_temp': weather_data['track_temp'],
                'humidity': weather_data['humidity'],
                'rainfall': weather_data['rainfall'],
                'wind_speed': weather_data['wind_speed'],
                'wind_direction': weather_data['wind_direction'],
                'overtake_next_2_laps': overtake,
                'accurate': lap['IsAccurate']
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

