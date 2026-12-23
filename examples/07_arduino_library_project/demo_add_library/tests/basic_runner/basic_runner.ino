#include <DemoAdd.h>

void setup()
{
  Serial.begin(115200);

  // pytest opens the port seconds after the board has started, so repeat until it answers.
  while (Serial.available() == 0)
  {
    Serial.println("READY");
    delay(200);
  }

  DemoAdd demo;
  int result = demo.add(1, 2);

  Serial.print("ADD_RESULT ");
  Serial.println(result);
}

void loop()
{
}
