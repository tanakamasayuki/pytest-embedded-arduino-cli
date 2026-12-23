#include <Preferences.h>

Preferences preferences;

// Counted on request, not at boot: opening the serial port resets some boards.
void countRun()
{
  preferences.begin("pytest-demo", false);
  unsigned int runCount = preferences.getUInt("run_count", 0);
  runCount += 1;
  preferences.putUInt("run_count", runCount);
  preferences.end();

  Serial.print("RUN_COUNT ");
  Serial.println(runCount);
}

void setup()
{
  Serial.begin(115200);
}

void loop()
{
  if (Serial.available() == 0)
  {
    return;
  }

  String line = Serial.readStringUntil('\n');
  line.trim();

  if (line == "?")
  {
    Serial.println("READY");
  }
  else if (line == "count")
  {
    countRun();
  }
}
