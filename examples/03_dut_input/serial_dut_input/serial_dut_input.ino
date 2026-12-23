String readLineFromSerial()
{
  String line = "";

  while (true)
  {
    while (Serial.available() == 0)
    {
      delay(10);
    }

    char ch = static_cast<char>(Serial.read());
    if (ch == '\r')
    {
      continue;
    }
    if (ch == '\n')
    {
      return line;
    }
    line += ch;
  }
}

void setup()
{
  Serial.begin(115200);

  // pytest opens the port seconds after the board has started, so repeat until it answers.
  while (Serial.available() == 0)
  {
    Serial.println("READY");
    delay(200);
  }

  String received = readLineFromSerial();
  Serial.print("RECEIVED ");
  Serial.println(received);
  Serial.println("OK");
}

void loop()
{
}
