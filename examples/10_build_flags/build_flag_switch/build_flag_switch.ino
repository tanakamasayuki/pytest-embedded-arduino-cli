void printFlags()
{
#ifdef PYTEST_BUILD
  Serial.println("PYTEST_BUILD enabled");
#else
  Serial.println("PYTEST_BUILD disabled");
#endif

#ifdef ENABLE_TEST_HOOKS
  Serial.println("TEST_HOOKS enabled");
#else
  Serial.println("TEST_HOOKS disabled");
#endif

#ifdef DISABLED_FLAG
  Serial.println("DISABLED_FLAG enabled");
#else
  Serial.println("DISABLED_FLAG disabled");
#endif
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
  else if (line == "flags?")
  {
    printFlags();
  }
}
