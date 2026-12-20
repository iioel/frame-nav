package com.photoframe.navbar;

import java.util.Calendar;
import java.util.Map;

/** Host-side unit tests for NavValidation (requires no Android SDK). */
public final class NavValidationTest {
  public static void main(String[] args) {
    testIsValidTime();
    testNextTriggerMillis();
    testBrightness();
    testUrlsAndApps();
    testParseQuery();
    System.out.println("All NavValidationTest assertions passed.");
  }

  private static void check(boolean cond, String msg) {
    if (!cond) throw new AssertionError("Assertion failed: " + msg);
  }

  private static void testIsValidTime() {
    check(NavValidation.isValidTime("00:00"), "00:00 valid");
    check(NavValidation.isValidTime("23:59"), "23:59 valid");
    check(NavValidation.isValidTime("07:05"), "07:05 valid");
    check(!NavValidation.isValidTime(null), "null invalid");
    check(!NavValidation.isValidTime(""), "empty invalid");
    check(!NavValidation.isValidTime("7:05"), "short invalid");
    check(!NavValidation.isValidTime("24:00"), "hour 24 invalid");
    check(!NavValidation.isValidTime("12:60"), "min 60 invalid");
    check(!NavValidation.isValidTime("12-30"), "dash invalid");
    check(!NavValidation.isValidTime("ab:cd"), "non-digits invalid");
  }

  private static void testNextTriggerMillis() {
    Calendar base = Calendar.getInstance();
    base.set(2026, Calendar.DECEMBER, 20, 15, 0, 0);
    base.set(Calendar.MILLISECOND, 0);
    long now = base.getTimeInMillis();

    // Later same day (22:30 > 15:00)
    long sleepMs = NavValidation.nextTriggerMillis("22:30", now);
    Calendar sleepCal = Calendar.getInstance();
    sleepCal.setTimeInMillis(sleepMs);
    check(sleepCal.get(Calendar.DAY_OF_MONTH) == 20, "same day for 22:30");
    check(sleepCal.get(Calendar.HOUR_OF_DAY) == 22 && sleepCal.get(Calendar.MINUTE) == 30, "22:30");

    // Earlier in the day (07:00 <= 15:00) rolls over to next day
    long wakeMs = NavValidation.nextTriggerMillis("07:00", now);
    Calendar wakeCal = Calendar.getInstance();
    wakeCal.setTimeInMillis(wakeMs);
    check(wakeCal.get(Calendar.DAY_OF_MONTH) == 21, "next day for 07:00");
    check(wakeCal.get(Calendar.HOUR_OF_DAY) == 7 && wakeCal.get(Calendar.MINUTE) == 0, "07:00");

    // Within 5s guard (15:00 vs 15:00) rolls over to next day
    long sameMinuteMs = NavValidation.nextTriggerMillis("15:00", now);
    Calendar sameCal = Calendar.getInstance();
    sameCal.setTimeInMillis(sameMinuteMs);
    check(sameCal.get(Calendar.DAY_OF_MONTH) == 21, "same minute rolls over");

    check(NavValidation.nextTriggerMillis("bad", now) == 0L, "invalid returns 0");
  }

  private static void testBrightness() {
    check(NavValidation.isValidBrightness(0), "0 valid");
    check(NavValidation.isValidBrightness(255), "255 valid");
    check(!NavValidation.isValidBrightness(-1), "-1 invalid");
    check(!NavValidation.isValidBrightness(256), "256 invalid");

    check(NavValidation.parseBrightness("0") == 0, "parse 0");
    check(NavValidation.parseBrightness("205") == 205, "parse 205");
    check(NavValidation.parseBrightness("255") == 255, "parse 255");
    check(NavValidation.parseBrightness("-1") == -1, "parse -1");
    check(NavValidation.parseBrightness("256") == -1, "parse 256");
    check(NavValidation.parseBrightness("abc") == -1, "parse abc");
    check(NavValidation.parseBrightness(null) == -1, "parse null");
  }

  private static void testUrlsAndApps() {
    check(NavValidation.isValidHttpUrl("http://192.168.1.10:8123"), "http valid");
    check(NavValidation.isValidHttpUrl("https://ha.home.eth1c.ch"), "https valid");
    check(!NavValidation.isValidHttpUrl("ftp://example.com"), "ftp invalid");
    check(!NavValidation.isValidHttpUrl(null), "null url invalid");

    check("com.wesbos.homehq".equals(NavValidation.resolveAppPackage("homehq")), "homehq pkg");
    check("com.immichframe.immichframe".equals(NavValidation.resolveAppPackage("immich")), "immich pkg");
    check(NavValidation.resolveAppPackage("other") == null, "unknown app null");
    check(NavValidation.resolveAppPackage(null) == null, "null app null");
  }

  private static void testParseQuery() {
    Map<String, String> m = NavValidation.parseQuery("sleep=22%3A30&wake=07%3A00&enabled=true");
    check("22:30".equals(m.get("sleep")), "decoded sleep");
    check("07:00".equals(m.get("wake")), "decoded wake");
    check("true".equals(m.get("enabled")), "decoded enabled");
    check(NavValidation.parseQuery("").isEmpty(), "empty query");
    check(NavValidation.parseQuery(null).isEmpty(), "null query");
  }
}
