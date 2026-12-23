#include <Preferences.h>

Preferences preferences;

void setup()
{
  Serial.begin(115200);

  // pytest opens the port seconds after the board has started, so repeat until it answers.
  while (Serial.available() == 0)
  {
    Serial.println("READY");
    delay(200);
  }

  preferences.begin("pytest-demo", false);
  unsigned int bootCount = preferences.getUInt("boot_count", 0);
  bootCount += 1;
  preferences.putUInt("boot_count", bootCount);
  preferences.end();

  Serial.print("BOOT_COUNT ");
  Serial.println(bootCount);
}

void loop()
{
}
