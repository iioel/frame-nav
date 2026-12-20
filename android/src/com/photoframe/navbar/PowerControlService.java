package com.photoframe.navbar;

import android.app.Service;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.IBinder;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.Map;

/** Minimal LAN HTTP API on port 8085 for Home Assistant sleep/wake/brightness/schedule control. */
public final class PowerControlService extends Service {
  static final int PORT = 8085;
  private volatile boolean running;
  private ServerSocket serverSocket;

  @Override
  public int onStartCommand(Intent intent, int flags, int startId) {
    if (!running) {
      running = true;
      new Thread(this::serveLoop, "frame-http-api").start();
    }
    return START_STICKY;
  }

  private void serveLoop() {
    try {
      serverSocket = new ServerSocket();
      serverSocket.setReuseAddress(true);
      serverSocket.bind(new InetSocketAddress(PORT));
      while (running) {
        Socket client = serverSocket.accept();
        new Thread(() -> handleClient(client), "frame-http-req").start();
      }
    } catch (IOException ignored) {
      running = false;
    }
  }

  private void handleClient(Socket sock) {
    try (Socket s = sock) {
      s.setSoTimeout(5000);
      BufferedReader in = new BufferedReader(
          new InputStreamReader(s.getInputStream(), StandardCharsets.US_ASCII));
      String requestLine = in.readLine();
      if (requestLine == null || requestLine.isEmpty()) return;
      String line;
      while ((line = in.readLine()) != null && !line.isEmpty()) {
        // Drain headers.
      }
      String[] parts = requestLine.split(" ");
      if (parts.length < 2) {
        writeJson(s.getOutputStream(), 400, "{\"ok\":false,\"error\":\"bad_request\"}");
        return;
      }
      String method = parts[0];
      if (!"GET".equals(method) && !"POST".equals(method)) {
        writeJson(s.getOutputStream(), 405, "{\"ok\":false,\"error\":\"method_not_allowed\"}");
        return;
      }

      String rawTarget = parts[1];
      int q = rawTarget.indexOf('?');
      String path = q >= 0 ? rawTarget.substring(0, q) : rawTarget;
      Map<String, String> query = NavValidation.parseQuery(q >= 0 ? rawTarget.substring(q + 1) : "");

      int code = 200;
      String body;
      switch (path) {
        case "/":
        case "/status":
          body = statusJson();
          break;
        case "/sleep": {
          boolean ok = PowerScheduler.doSleep();
          code = ok ? 200 : 500;
          body = "{\"ok\":" + ok + ",\"action\":\"sleep\"}";
          break;
        }
        case "/wake": {
          boolean ok = PowerScheduler.doWake(this);
          code = ok ? 200 : 500;
          body = "{\"ok\":" + ok + ",\"action\":\"wake\"}";
          break;
        }
        case "/brightness": {
          int val = NavValidation.parseBrightness(query.get("value"));
          if (val < 0) {
            code = 400;
            body = "{\"ok\":false,\"error\":\"value must be 0..255\"}";
          } else {
            boolean ok = PowerScheduler.setBrightness(val);
            code = ok ? 200 : 500;
            body = "{\"ok\":" + ok + ",\"brightness\":" + val + "}";
          }
          break;
        }
        case "/schedule": {
          String sleep = query.get("sleep");
          String wake = query.get("wake");
          String enabledStr = query.get("enabled");
          SharedPreferences p = PowerScheduler.prefs(this);
          SharedPreferences.Editor ed = p.edit();
          if (sleep != null) {
            if (!sleep.isEmpty() && !NavValidation.isValidTime(sleep)) {
              code = 400;
              body = "{\"ok\":false,\"error\":\"invalid sleep HH:MM\"}";
              break;
            }
            ed.putString("sleep_time", sleep);
          }
          if (wake != null) {
            if (!wake.isEmpty() && !NavValidation.isValidTime(wake)) {
              code = 400;
              body = "{\"ok\":false,\"error\":\"invalid wake HH:MM\"}";
              break;
            }
            ed.putString("wake_time", wake);
          }
          if (enabledStr != null) {
            ed.putBoolean("schedule_enabled", Boolean.parseBoolean(enabledStr));
          } else if (sleep != null || wake != null) {
            ed.putBoolean("schedule_enabled", true);
          }
          ed.apply();
          PowerScheduler.applySchedule(this);
          body = statusJson();
          break;
        }
        case "/open": {
          String app = query.get("app");
          String pkg = NavValidation.resolveAppPackage(app);
          if (pkg == null) {
            code = 400;
            body = "{\"ok\":false,\"error\":\"app must be homehq or immich\"}";
          } else {
            Intent launch = getPackageManager().getLaunchIntentForPackage(pkg);
            boolean ok = false;
            if (launch != null) {
              try {
                startActivity(launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                ok = true;
              } catch (ActivityNotFoundException ignored) {}
            }
            code = ok ? 200 : 500;
            body = "{\"ok\":" + ok + ",\"app\":\"" + app + "\"}";
          }
          break;
        }
        default:
          code = 404;
          body = "{\"ok\":false,\"error\":\"not_found\"}";
          break;
      }
      writeJson(s.getOutputStream(), code, body);
    } catch (IOException ignored) {}
  }

  private String statusJson() {
    SharedPreferences p = PowerScheduler.prefs(this);
    boolean awake = PowerScheduler.isInteractive(this);
    int brightness = PowerScheduler.getBrightness(this);
    boolean sched = p.getBoolean("schedule_enabled", false);
    String sleep = p.getString("sleep_time", "");
    String wake = p.getString("wake_time", "");
    long nextSleep = p.getLong("next_sleep_ms", 0L) / 1000L;
    long nextWake = p.getLong("next_wake_ms", 0L) / 1000L;
    return "{"
        + "\"ok\":true,"
        + "\"awake\":" + awake + ","
        + "\"brightness\":" + brightness + ","
        + "\"schedule_enabled\":" + sched + ","
        + "\"sleep_time\":\"" + sleep + "\","
        + "\"wake_time\":\"" + wake + "\","
        + "\"next_sleep_epoch\":" + nextSleep + ","
        + "\"next_wake_epoch\":" + nextWake
        + "}";
  }

  private static void writeJson(OutputStream out, int code, String body) throws IOException {
    byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
    String status = code == 200 ? "OK" : code == 400 ? "Bad Request"
        : code == 404 ? "Not Found" : code == 405 ? "Method Not Allowed" : "Error";
    String hdr = "HTTP/1.1 " + code + " " + status + "\r\n"
        + "Content-Type: application/json\r\n"
        + "Content-Length: " + bytes.length + "\r\n"
        + "Connection: close\r\n\r\n";
    out.write(hdr.getBytes(StandardCharsets.US_ASCII));
    out.write(bytes);
    out.flush();
  }

  @Override
  public void onDestroy() {
    running = false;
    if (serverSocket != null) {
      try {
        serverSocket.close();
      } catch (IOException ignored) {}
    }
    super.onDestroy();
  }

  @Override
  public IBinder onBind(Intent intent) {
    return null;
  }
}
