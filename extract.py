import fastf1
import pandas as pd
import datetime

rows = []

# Get 2025 schedule (excluding testing)
schedule = fastf1.get_event_schedule(2025, include_testing=False)

# For each event in the year
for event in schedule.itertuples():
    # Only get events that are before today! Today being whenever this script is ran.
    if event.EventDate > pd.Timestamp(datetime.date.today()):
        break

    # Load the race session for this round
    race = fastf1.get_session(2025, event.RoundNumber, 'R')
    race.load()

    # We get race specific info
    track_name = race.event['EventName']
    weather = race.weather_data
    total_laps = int(race.laps['LapNumber'].max())

    # For each driver in the race (not always the same drivers)
    for drv in race.drivers:
        # We get the laps of that driver in said race
        drv_laps = race.laps.pick_drivers(drv).reset_index(drop=True)

        # For each lap, from lap 1 to the last lap
        for lap_number in range(1, total_laps + 1):

            lap_row = drv_laps[drv_laps['LapNumber'] == lap_number]
            if lap_row.empty:
                continue

            lap = lap_row.iloc[0]

            driver = lap['Driver']
            team = lap['Team']
            position = lap['Position']
            tire = lap['Compound']
            lap_time = lap['LapTime'].total_seconds() if pd.notna(lap['LapTime']) else None
            tire_age = lap['TyreLife']

            # Gap to car ahead
            lap_all = race.laps[race.laps['LapNumber'] == lap_number].sort_values('Position')
            ahead_row = lap_all[lap_all['Position'] == position - 1]
            if not ahead_row.empty and pd.notna(lap['Time']) and pd.notna(ahead_row.iloc[0]['Time']):
                gap_to_ahead = (lap['Time'] - ahead_row.iloc[0]['Time']).total_seconds()
            else:
                gap_to_ahead = None

            # Relative pace (last 3 laps vs field)
            recent_laps = drv_laps[(drv_laps['LapNumber'] >= lap_number - 2) & (drv_laps['LapNumber'] <= lap_number)]
            driver_avg = recent_laps['LapTime'].dt.total_seconds().mean()
            field_laps = race.laps[(race.laps['LapNumber'] >= lap_number - 2) & (race.laps['LapNumber'] <= lap_number)]
            field_avg = field_laps['LapTime'].dt.total_seconds().mean()
            relative_pace = driver_avg - field_avg if pd.notna(driver_avg) and pd.notna(field_avg) else None

            # Approx DRS available
            drs_available = 1 if gap_to_ahead is not None and gap_to_ahead < 1.0 else 0

            # Target: did position improve in next 2 laps?
            future_laps = drv_laps[drv_laps['LapNumber'].isin([lap_number + 1, lap_number + 2])]
            next_pos = future_laps['Position'].min() if not future_laps.empty else None
            overtake = 1 if next_pos is not None and next_pos < position else 0

            # Weather at lap start time
            lap_time_ref = lap['LapStartTime']
            w = weather.iloc[(weather['Time'] - lap_time_ref).abs().argsort()[:1]].iloc[0]
            
            # Structure of the csv file
            rows.append({
                'track': track_name,
                'lap': lap_number,
                'driver': driver,
                'team': team,
                'position': position,
                'tire_compound': tire,
                'tire_age': tire_age,
                'lap_time': lap_time,
                'gap_to_ahead': gap_to_ahead,
                'relative_pace': relative_pace,
                'drs_available': drs_available,
                'air_temp': w['AirTemp'],
                'track_temp': w['TrackTemp'],
                'humidity': w['Humidity'],
                'rainfall': w['Rainfall'],
                'overtake_next_2_laps': overtake
            })

# Save everything
df = pd.DataFrame(rows)
df.to_csv('laps_2025.csv', index=False)

