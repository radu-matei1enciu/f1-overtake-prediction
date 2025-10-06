# F1 Overtaking Prediction Dataset

## Overview
This dataset contains lap-by-lap telemetry data from Formula 1 races, designed for predicting whether a driver will overtake another car in the next 2 laps.

---

## Target Variable

**`overtake_next_2_laps`** - Will the driver overtake in the next two laps?

---

## Features

### Race Context
| Feature | Description |
|---------|-------------|
| `track` | The race track of the race |
| `lap` | Lap number |
| `driver` | First three letters of their name, used to identify easily |
| `team` | The name of the driver's team |
| `position` | The current position of the driver in that lap |

### Tire Data
| Feature | Description |
|---------|-------------|
| `tire_compound` | SOFT, MEDIUM, HARD are dry tires (soft being faster, hard lasting longer), INTERMEDIATE and WET are for light rain and heavy rain |
| `tire_life` | The number of laps completed with those tires |
| `fresh_tire` | Boolean representing if tires are new this lap |
| `stint` | Stint number (if they have done 0 stops, it's their first stint; if they have done 1 stop, it's their second stint, etc.) |

### Performance Data
| Feature | Description |
|---------|-------------|
| `lap_time` | How long did the lap take to complete |
| `s1`, `s2`, `s3` | Sector recorded times |
| `speed_i1` | Speedtrap sector 1 [km/h] |
| `speed_i2` | Speedtrap sector 2 [km/h] |
| `speed_fl` | Speedtrap at finish line [km/h] |
| `speed_st` | Speedtrap on longest straight (Not sure) [km/h] |

### Track Conditions
| Feature | Description |
|---------|-------------|
| `track_status` | A string that contains track status numbers for all track status that occurred during this lap |

**Track Status Codes:**
- `'1'` - Track clear (beginning of session or to indicate the end of another status)
- `'2'` - Yellow flag (sectors are unknown)
- `'3'` - ??? Never seen so far, does not exist?
- `'4'` - Safety Car
- `'5'` - Red Flag
- `'6'` - Virtual Safety Car deployed
- `'7'` - Virtual Safety Car ending (as indicated on the drivers steering wheel, on TV and so on; status '1' will mark the actual end)

### Weather Data
| Feature | Description |
|---------|-------------|
| `air_temp` | Air temperature |
| `track_temp` | Track temperature |
| `humidity` | Humidity |
| `rainfall` | Boolean, true when it is raining |
| `wind_speed` | Wind speed [m/s] |
| `wind_direction` | Wind direction [°] (0°-359°) |

### Data Quality
| Feature | Description |
|---------|-------------|
| `accurate` | Indicates that the lap start and end time are synced correctly with other laps. Do not confuse this with the accuracy of the lap time or sector times. They are always considered to be accurate if they exist! If this value is True, the lap has passed a basic accuracy check for timing data. This does not guarantee accuracy but laps marked as inaccurate need to be handled with caution. They might contain errors which cannot be spotted easily. Laps need to satisfy the following criteria to be marked as accurate: <br>• Not an inlap or outlap <br>• Set under green or yellow flag (the API sometimes has issues with data from SC/VSC laps) <br>• Is not the first lap after a safety car period (issues with SC/VSC might still appear on the first lap after it has ended) <br>• Has a value for lap time and all sector times <br>• The sum of the sector times matches the lap time (If this were to ever occur, it would also be logged separately as a data integrity error. You usually don't need to worry about this.) |

---

## Extra Feature Ideas

| Feature | Description |
|---------|-------------|
| `gap_to_ahead` | How many seconds is the person ahead? NaN when in first place |
| `relative_pace` | How fast is the driver compared to the rest? (Negative means faster, positive means slower) |
| `drs_available` | Does the driver have DRS available? True when gap is smaller than 1s |

---

## Data Source

**Link to FastF1 documentation:** https://docs.fastf1.dev/

**Interesting link for more data:** https://www.f1-tempo.com/