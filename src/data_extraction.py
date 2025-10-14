import fastf1
import pandas as pd
import datetime


def check_overtake_next_2_laps(driver_laps, all_laps, lap_number, current_position) -> int:
    """Check if driver made a genuine on-track overtake in next 2 laps."""
    future_laps = driver_laps[driver_laps['LapNumber'].isin([lap_number + 1, lap_number + 2])]
    if future_laps.empty:
        return 0
    next_pos = future_laps['Position'].min()
    if next_pos >= current_position:
        return 0
    cars_ahead = all_laps[
        (all_laps['LapNumber'] == lap_number) &
        (all_laps['Position'] < current_position) &
        (all_laps['Position'] >= next_pos)
    ]
    for _, car_ahead in cars_ahead.iterrows():
        driver_nr = car_ahead['DriverNumber']
        car_ahead_tire_age = car_ahead['TyreLife']
        car_future = all_laps[
            (all_laps['DriverNumber'] == driver_nr) &
            (all_laps['LapNumber'].isin([lap_number + 1, lap_number + 2]))
        ]
        if car_future.empty:
            return 0  # retired
        if pd.notna(car_ahead_tire_age):
            future_ages = car_future['TyreLife'].dropna()
            if not future_ages.empty and (future_ages < car_ahead_tire_age).any():
                return 0  # pitted
    return 1  # genuine overtake


def get_weather_at_lap(weather, lap) -> dict:
    """Get weather conditions at lap start time."""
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


def get_event_schedule(year: int, n: int) -> pd.DataFrame:
    """Get last [n] past F1 events of [year]."""
    schedule = fastf1.get_event_schedule(year, include_testing=False)
    today = pd.Timestamp(datetime.date.today())
    return schedule[schedule['EventDate'] < today].tail(n)


def get_data_of_race(race) -> list[dict]:
    """Extract detailed lap data for each driver in the given race session."""
    race.load()
    race_data = []
    weather = race.weather_data
    all_laps = race.laps
    track_name = race.event['EventName']

    for driver_nr in race.drivers:
        driver_laps = all_laps.pick_drivers(driver_nr)
        if driver_laps.empty:
            continue
        first_lap = driver_laps.iloc[0]
        driver = first_lap['Driver']
        team = first_lap['Team']
        for _, lap in driver_laps.iterrows():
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


def extract_fastf1_data(year: int = datetime.datetime.now().year, n: int = 2) -> pd.DataFrame:
    """Extract data for last [n] races of a given year."""
    dataset = []
    for event in get_event_schedule(year,n).itertuples():
        dataset.extend(get_data_of_race(fastf1.get_session(event.EventDate.year, event.RoundNumber, 'R')))
    df = pd.DataFrame(dataset)
    return df


def save_to_csv(df: pd.DataFrame, path: str = "laps.csv"):
    df.to_csv(path, index=False)
    print(f"✅ Saved dataset to {path}")