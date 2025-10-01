## Explanation of features and target

Features:
1. track = The race track of the race
2. lap = Lap number
3. driver = First three letter of their name, used to identify easily
4. team = The name of the driver's team
5. position = The current position of the driver in that lap
6. tire_compound = SOFT,MEDIUM,HARD are dry tires, soft being faster, and hard lasting longer, INTERMEDIATE AND WET are for light rain and heavy rain
7. tire_life = The number of laps completed with those tires
8. fresh_tire = Boolean representing if tires are new this lap
9. lap_time = How long did the lap take to complete
10. stint = Stint number ( if they have done 0 stops, it s their first sting, if they have done 1 stop, it s their second stint, etc.)
11. 
    SpeedI1 (float): Speedtrap sector 1 [km/h]

    SpeedI2 (float): Speedtrap sector 2 [km/h]

    SpeedFL (float): Speedtrap at finish line [km/h]

    SpeedST (float): Speedtrap on longest straight (Not sure) [km/h]

10. s1,s2 and s3 = Sector recorded times
11. track_status = A string that contains track status numbers for all track status that occurred during this lap.
    1’: Track clear (beginning of session or to indicate the end

    of another status)

    ‘2’: Yellow flag (sectors are unknown)

    ‘3’: ??? Never seen so far, does not exist?

    ‘4’: Safety Car

    ‘5’: Red Flag

    ‘6’: Virtual Safety Car deployed

    ‘7’: Virtual Safety Car ending (As indicated on the drivers steering wheel, on tv and so on; status ‘1’ will mark the actual end)

12. air_temp = Air temperature
13. track_temp = Track temperature
14. humidity = Humidity
15. rainfall = Boolean, true when it is raining
16. wind_speed = Wind speed [m/s]
17. wind_direction = Wind direction [°] (0°-359°)
18. accurate =  Indicates that the lap start and end time are synced correctly with other laps. Do not confuse this with the accuracy of the lap time or sector times. They are always considered to be accurate if they exist! If this value is True, the lap has passed as basic accuracy check for timing data. This does not guarantee accuracy but laps marked as inaccurate need to be handled with caution. They might contain errors which can not be spotted easily. Laps need to satisfy the following criteria to be marked as accurate

Extra feature ideas:
- gat_to_ahead = How many seconds is the person ahead? NaN when in first place
- relative_pace = How fast is the driver compared to the rest? (Negative means faster, positive means slower)
- drs_available = Does the driver have drs available? True when gap is smaller than 1s

The target: 
- overtake_next_2_laps = Will the driver overtake in the next two laps?

*Link to fastf1 documentation*: https://docs.fastf1.dev/ 
