## Explanation of features and target

Features:
1. track = The race track of the race
2. lap = Lap number
3. driver = First three letter of their name, used to identify easily
4. team = The name of the driver's team
5. position = The current position of the driver in that lap
6. tire_compound = SOFT,MEDIUM,HARD are dry tires, soft being faster, and hard lasting longer, INTERMEDIATE AND WET are for light rain and heavy rain
7. tire_life = The number of laps completed with those tires
8. lap_time = How long did the lap take to complete
9. air_temp = Air temperature
10. track_temp = Track temperature
11. humidity = Humidity
12. rainfall = Boolean, true when it is raining

Extra feature ideas:
- gat_to_ahead = How many seconds is the person ahead? NaN when in first place
- relative_pace = How fast is the driver compared to the rest? (Negative means faster, positive means slower)
- drs_available = Does the driver have drs available? True when gap is smaller than 1s

The target: 
- overtake_next_2_laps = Will the driver overtake in the next two laps?

*Link to fastf1 documentation*: https://docs.fastf1.dev/ 
