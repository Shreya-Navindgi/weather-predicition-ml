# B1 Sensor node

**Responsibility (one sentence):** on the Raspberry Pi, read temperature and humidity from the DHT11 and pressure from the BMP280, and log the readings as rows for the rest of the pipeline.
**Not responsible for:** uploading to Hugging Face (B2) or predicting (B5, B6).

**My part of the project (Shreya):** the hardware setup: the Raspberry Pi, the two sensors on a solderless breadboard, and reading data out of them.

Source for this page: the project report (ch. 4.1, 4.1.1, 4.1.3, "D. Hardware Components") and the IEEE paper (§IV-A, §IV-B, §V-D). The reading script itself is not in any repo (FN12), so the DHT11 pin below is an assumption (it appears in no figure); everything else comes from the report, the paper or the Pi's fixed pinout.

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| DHT11 signal | One GPIO pin, single-wire serial protocol (report, "D. Hardware Components") | Digital frame with relative humidity and temperature | 62 %, 27 °C | Yes |
| BMP280 registers | I²C: SDA and SCL lines (report, "D. Hardware Components") | Barometric pressure | 912.4 hPa | Yes |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| Daily row | B2 | K1 | `2026-05-03,60,911.0` |

## Steps
1. Initialise: the Pi powers on and checks that both sensors respond (report flowchart, "Start & Initialize").
2. Every few seconds, read the DHT11 on GPIO 4 for relative humidity and temperature (report, "D. Hardware Components"; pin assumed).
3. Read the BMP280 over I²C (GPIO 2/3) for atmospheric pressure, and the LDR through the ADS1015 at 0x48. The BMP280 is the sensor that matters for rain, since pressure drops come before storms (report and paper §IV-A).
4. Store: write the readings to a local CSV on the Pi and sync them to the cloud (Hugging Face), building the history the models use; then loop back to step 2 (report ch. 4.1 "Data Storage" and flowchart steps 3 and 6).

## Config
| Key | Value | Why this value | Source |
|---|---|---|---|
| Board | Raspberry Pi 3 Model B+ (report also allows a Pi 4) | Runs full Linux, so the Python ML models can run on the device; Wi-Fi for cloud sync; 40-pin GPIO header | Paper §IV-A; report "D. Hardware Components" |
| Humidity / temperature sensor | DHT11 | Low cost; capacitive humidity sensor plus thermistor | Report "D. Hardware Components" |
| Pressure sensor | BMP280 | High-precision barometric pressure over I²C | Report "D. Hardware Components" |
| I²C pins (BMP280, ADS1015) | SDA = GPIO 2 (physical pin 3), SCL = GPIO 3 (physical pin 5), with pull-up resistors to VDD | The Pi's I²C bus 1; both I²C devices share it | Paper Fig. 9 |
| ADS1015 ADC | I²C address `0x48` (ADDR tied to GND); inputs AIN0-AIN3 → ADC0-ADC3 | Lets the Pi, which has no analog inputs, read analog sensors | Paper Fig. 9 |
| LDR (light sensor) | On ADC0 (AIN0), in a divider with R3 = 330 Ω to ground | The example analog sensor on the ADC | Paper Fig. 9 |
| DHT11 data pin | GPIO 4 (physical pin 7), **assumed** | The DHT11 is not drawn in Fig. 9 or readable in the Fig. 4.2 photo; GPIO 4 is the usual pin for it. Correct it if yours was different | Assumption |
| Sampling interval | Every few seconds | Matches the report's flowchart ("updating … every few seconds") | Report ch. 4.1.3 |
| Wiring | Solderless breadboard, no soldering | Easy to rewire while testing | Report ch. 4.1.1 |

## State
Readings appended to a local CSV on the Pi, so they survive a restart; copied to the cloud store.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| A sensor doesn't respond at start-up | Unknown: script not in repo | Stop at step 1 with exit status 1 | `sensor_init_failed` |
| DHT11 read fails (its checksum fails now and then) | Unknown: script not in repo | Skip that reading and log it | `sensor_read_failed` |
| No readings for a whole day | Unknown | Write no row; B2's Open-Meteo row fills the day | `sensor_read_failed` |

## Log events
| event | when | fields |
|---|---|---|
| `sensor_init_failed` | step 1 | `counts.sensor` |
| `sensor_read` | steps 2-3 | `counts.humidity`, `counts.temperature`, `counts.pressure` |
| `sensor_read_failed` | step 2 | `counts.retries` |
| `row_written` | step 4 | `counts.readings` |

## Code
As-is: **not in any repo** (finding FN12). Only the wiring is documented (report Fig. 4.2 breadboard photo, Fig. 4.7 Pi pin diagram, paper Fig. 9). To-be: `src/sensors.py`, from the script used in the hardware demo.

## Open questions
- The DHT11 also measures temperature. Logging it would give the measured temperature the models can be scored against (FN5).
- The report's abstract mentions air-quality monitoring; no air-quality sensor appears in the hardware list.
