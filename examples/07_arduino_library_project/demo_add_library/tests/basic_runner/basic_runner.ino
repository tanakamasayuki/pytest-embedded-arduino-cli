#include <DemoAdd.h>

void addNumbers()
{
  DemoAdd demo;
  int result = demo.add(1, 2);

  Serial.print("ADD_RESULT ");
  Serial.println(result);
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
  else if (line == "add")
  {
    addNumbers();
  }
}
