package com.photoframe.navbar;

import java.io.IOException;
import java.net.URLDecoder;
import java.util.Calendar;
import java.util.HashMap;
import java.util.Map;

/** Pure Java validation, schedule calculation, and HTTP query helpers (unit-tested on host). */
final class NavValidation {
  private NavValidation() {}

  static boolean isValidTime(String hhmm) {
    if (hhmm == null || hhmm.length() != 5 || hhmm.charAt(2) != ':') return false;
    try {
      int h = Integer.parseInt(hhmm.substring(0, 2));
      int m = Integer.parseInt(hhmm.substring(3, 5));
      return h >= 0 && h <= 23 && m >= 0 && m <= 59;
    } catch (NumberFormatException e) {
      return false;
    }
  }

  static long nextTriggerMillis(String hhmm, long nowMillis) {
    if (!isValidTime(hhmm)) return 0L;
    int h = Integer.parseInt(hhmm.substring(0, 2));
    int m = Integer.parseInt(hhmm.substring(3, 5));
    Calendar cal = Calendar.getInstance();
    cal.setTimeInMillis(nowMillis);
    cal.set(Calendar.HOUR_OF_DAY, h);
    cal.set(Calendar.MINUTE, m);
    cal.set(Calendar.SECOND, 0);
    cal.set(Calendar.MILLISECOND, 0);
    if (cal.getTimeInMillis() <= nowMillis + 5000L) {
      cal.add(Calendar.DAY_OF_YEAR, 1);
    }
    return cal.getTimeInMillis();
  }

  static boolean isValidBrightness(int value) {
    return value >= 0 && value <= 255;
  }

  static int parseBrightness(String raw) {
    if (raw == null) return -1;
    try {
      int value = Integer.parseInt(raw);
      return isValidBrightness(value) ? value : -1;
    } catch (NumberFormatException e) {
      return -1;
    }
  }

  static boolean isValidHttpUrl(String url) {
    return url != null && (url.startsWith("http://") || url.startsWith("https://"));
  }

  static String resolveAppPackage(String app) {
    if ("immich".equals(app)) return "com.immichframe.immichframe";
    if ("homehq".equals(app)) return "com.wesbos.homehq";
    return null;
  }

  static Map<String, String> parseQuery(String q) {
    Map<String, String> map = new HashMap<>();
    if (q == null || q.isEmpty()) return map;
    for (String pair : q.split("&")) {
      int eq = pair.indexOf('=');
      if (eq <= 0) continue;
      try {
        String k = URLDecoder.decode(pair.substring(0, eq), "UTF-8");
        String v = URLDecoder.decode(pair.substring(eq + 1), "UTF-8");
        map.put(k, v);
      } catch (IOException | IllegalArgumentException ignored) {}
    }
    return map;
  }
}
