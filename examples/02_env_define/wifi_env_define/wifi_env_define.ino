#include <WiFi.h>

constexpr int WIFI_ATTEMPTS = 3;
constexpr unsigned long WIFI_ATTEMPT_MS = 20000;

void connectWifi()
{
  if (String(WIFI_SSID).isEmpty())
  {
    Serial.println("WIFI_ERROR missing_ssid");
    return;
  }

  WiFi.mode(WIFI_STA);

  // Joining usually takes a few seconds but occasionally stalls, so start over a few times.
  for (int attempt = 0; attempt < WIFI_ATTEMPTS && WiFi.status() != WL_CONNECTED; attempt++)
  {
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

    const unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_ATTEMPT_MS)
    {
      delay(250);
    }
  }

  if (WiFi.status() != WL_CONNECTED)
  {
    Serial.printf("WIFI_ERROR connect_failed %d\n", static_cast<int>(WiFi.status()));
    return;
  }

  Serial.print("WIFI_OK ");
  Serial.println(WiFi.localIP());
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
  else if (line == "connect")
  {
    connectWifi();
  }
}
