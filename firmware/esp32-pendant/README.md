# ESP32 demo pendant (optional)

Session 2 said a recorded video with a real device is "a better selling point". This sketch turns an ESP32 dev board with one push button into Arthur's alarm pendant, doing exactly what the `/pendant/D102` phone page does.

| Pendant | What it means |
|---|---|
| LED on | Connected |
| LED off | No network (stuck after the outage) |
| LED blinking | Restarting |
| Short press | SOS / TEST: sends a test signal to CheckBack |
| Hold 2 s | Restart the pendant |

## Set up (about 15 minutes)

1. Parts: any ESP32 dev board (~A$10–20), a push button, two jumper wires. Button between **GPIO 4** and **GND**.
2. Arduino IDE → Boards Manager → install **esp32** (Espressif) → board **ESP32 Dev Module**.
3. Copy `secrets.example.h` to `secrets.h`, fill in the Wi-Fi (use the same hotspot as the laptop) and the address `.\start-demo.ps1 -Phones` prints.
4. Upload, open the Serial Monitor at 115200 baud: you should see `claim -> 200`.
5. In the demo: at the Recovery step, approve Sam's text, hold the button 2 s, wait for the LED to stay on, press once. Sam's phone gets the test; Arthur turns green.

**Status:** written against the standard ESP32 Arduino core (`WiFi.h`, `HTTPClient.h`) but not compiled on the authoring machine, which has no Arduino toolchain. Compile and try it once before filming. `secrets.h` is git-ignored.
