package com.photoframe.navbar;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.TextView;

public final class MainActivity extends Activity {
  private TextView statusText;
  private Switch bootSwitch;

  @Override
  protected void onCreate(Bundle savedInstanceState) {
    super.onCreate(savedInstanceState);
    applyExtras(getIntent());
    startService(new Intent(this, PowerControlService.class));

    LinearLayout root = new LinearLayout(this);
    root.setOrientation(LinearLayout.VERTICAL);
    int pad = Math.round(24 * getResources().getDisplayMetrics().density);
    root.setPadding(pad, pad, pad, pad);

    statusText = new TextView(this);
    statusText.setTextSize(18);
    root.addView(statusText);

    bootSwitch = new Switch(this);
    bootSwitch.setText("Open Home Assistant (Home HQ) at boot");
    bootSwitch.setTextSize(17);
    bootSwitch.setOnCheckedChangeListener((btn, checked) ->
        prefs().edit().putBoolean("boot_open_ha", checked).apply());
    root.addView(bootSwitch);

    addButton(root, "Open Home Assistant (Home HQ)", () ->
        open(getPackageManager().getLaunchIntentForPackage("com.wesbos.homehq")));
    addButton(root, "Open Home Assistant (Firefox)", () -> {
      String url = prefs().getString("ha_url", BootReceiver.DEFAULT_HA_URL);
      open(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).setPackage(BootLaunchService.FIREFOX));
    });
    addButton(root, "Open ImmichFrame", () ->
        open(getPackageManager().getLaunchIntentForPackage("com.immichframe.immichframe")));
    addButton(root, "Accessibility settings", () ->
        open(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
    addButton(root, "Android settings", () ->
        open(new Intent(Settings.ACTION_SETTINGS)));

    setContentView(root);
  }

  @Override
  protected void onNewIntent(Intent intent) {
    super.onNewIntent(intent);
    applyExtras(intent);
    refresh();
  }

  @Override
  protected void onResume() {
    super.onResume();
    refresh();
  }

  private void applyExtras(Intent intent) {
    if (intent == null) return;
    SharedPreferences.Editor ed = prefs().edit();
    String url = intent.getStringExtra("ha_url");
    if (NavValidation.isValidHttpUrl(url)) {
      ed.putString("ha_url", url);
    }
    if (intent.hasExtra("boot_open_ha")) {
      ed.putBoolean("boot_open_ha", intent.getBooleanExtra("boot_open_ha", true));
    }
    ed.apply();
  }

  private void refresh() {
    String url = prefs().getString("ha_url", BootReceiver.DEFAULT_HA_URL);
    boolean boot = prefs().getBoolean("boot_open_ha", true);
    boolean sched = prefs().getBoolean("schedule_enabled", false);
    String sleep = prefs().getString("sleep_time", "--:--");
    String wake = prefs().getString("wake_time", "--:--");
    bootSwitch.setChecked(boot);
    statusText.setText("Floating Nav Bar: "
        + (NavAccessibilityService.isConnected() ? "Active" : "Disabled (enable in Accessibility)")
        + "\nHTTP API: port " + PowerControlService.PORT
        + "\nSchedule: " + (sched ? ("Sleep " + sleep + " / Wake " + wake) : "Off")
        + "\nHome Assistant URL: " + url + "\n");
  }

  private void addButton(LinearLayout root, String label, Runnable action) {
    Button b = new Button(this);
    b.setText(label);
    b.setTextSize(17);
    b.setOnClickListener(v -> action.run());
    root.addView(b);
  }

  private void open(Intent intent) {
    if (intent == null) return;
    try {
      startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    } catch (ActivityNotFoundException ignored) {}
  }

  private SharedPreferences prefs() {
    return getSharedPreferences("navbar", MODE_PRIVATE);
  }
}
