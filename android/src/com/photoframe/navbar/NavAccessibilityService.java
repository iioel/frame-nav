package com.photoframe.navbar;

import android.accessibilityservice.AccessibilityService;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.List;

/** Floating Back / Home / Recents overlay for frames whose SystemUI omits the navigation bar. */
public final class NavAccessibilityService extends AccessibilityService {
  private static NavAccessibilityService instance;
  private WindowManager windows;
  private LinearLayout bar;
  private WindowManager.LayoutParams position;
  private final List<View> navButtons = new ArrayList<>();
  private Button toggleButton;
  private boolean collapsed;

  static boolean isConnected() {
    return instance != null;
  }

  @Override
  protected void onServiceConnected() {
    instance = this;
    startService(new Intent(this, PowerControlService.class));
    windows = (WindowManager) getSystemService(WINDOW_SERVICE);
    SharedPreferences prefs = getSharedPreferences("navbar", MODE_PRIVATE);
    collapsed = prefs.getBoolean("collapsed", false);

    bar = new LinearLayout(this);
    bar.setGravity(Gravity.CENTER_VERTICAL);
    bar.setPadding(dp(4), dp(4), dp(4), dp(4));

    GradientDrawable background = new GradientDrawable();
    background.setColor(Color.argb(220, 24, 24, 24));
    background.setCornerRadius(dp(16));
    background.setStroke(dp(1), Color.argb(140, 180, 180, 180));
    bar.setBackground(background);

    position = new WindowManager.LayoutParams(
        WindowManager.LayoutParams.WRAP_CONTENT,
        WindowManager.LayoutParams.WRAP_CONTENT,
        WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
            | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
        PixelFormat.TRANSLUCENT);
    position.gravity = Gravity.BOTTOM | Gravity.RIGHT;
    position.x = prefs.getInt("nav_x", dp(16));
    position.y = prefs.getInt("nav_y", dp(16));
    position.setTitle("Frame Nav Bar");

    TextView handle = new TextView(this);
    handle.setText("\u22ee");
    handle.setTextColor(Color.LTGRAY);
    handle.setTextSize(22);
    handle.setGravity(Gravity.CENTER);
    handle.setContentDescription("Drag navigation bar");
    bar.addView(handle, new LinearLayout.LayoutParams(dp(34), dp(44)));
    handle.setOnTouchListener(new View.OnTouchListener() {
      float startX;
      float startY;
      int oldX;
      int oldY;

      @Override
      public boolean onTouch(View view, MotionEvent event) {
        if (event.getActionMasked() == MotionEvent.ACTION_DOWN) {
          startX = event.getRawX();
          startY = event.getRawY();
          oldX = position.x;
          oldY = position.y;
        } else if (event.getActionMasked() == MotionEvent.ACTION_MOVE) {
          int maxX = Math.max(0, getResources().getDisplayMetrics().widthPixels - bar.getWidth());
          int maxY = Math.max(0, getResources().getDisplayMetrics().heightPixels - bar.getHeight());
          position.x = Math.max(0, Math.min(maxX, oldX - (int) (event.getRawX() - startX)));
          position.y = Math.max(0, Math.min(maxY, oldY - (int) (event.getRawY() - startY)));
          windows.updateViewLayout(bar, position);
        } else if (event.getActionMasked() == MotionEvent.ACTION_UP) {
          getSharedPreferences("navbar", MODE_PRIVATE).edit()
              .putInt("nav_x", position.x)
              .putInt("nav_y", position.y)
              .apply();
          view.performClick();
        }
        return true;
      }
    });

    navButtons.add(addButton("\u25c1 Back", v -> performGlobalAction(GLOBAL_ACTION_BACK)));
    navButtons.add(addButton("\u25cb Home", v -> performGlobalAction(GLOBAL_ACTION_HOME)));
    navButtons.add(addButton("\u25a2 Apps", v -> performGlobalAction(GLOBAL_ACTION_RECENTS)));

    toggleButton = addButton(collapsed ? "\u2039" : "\u203a", v -> {
      collapsed = !collapsed;
      getSharedPreferences("navbar", MODE_PRIVATE).edit().putBoolean("collapsed", collapsed).apply();
      applyCollapsedState();
    });
    toggleButton.setPadding(dp(10), 0, dp(10), 0);

    applyCollapsedState();
    windows.addView(bar, position);
  }

  private Button addButton(String label, View.OnClickListener click) {
    Button button = new Button(this);
    button.setText(label);
    button.setAllCaps(false);
    button.setTextColor(Color.WHITE);
    button.setTextSize(15);
    button.setBackgroundColor(Color.TRANSPARENT);
    button.setMinimumWidth(0);
    button.setMinWidth(0);
    button.setPadding(dp(12), 0, dp(12), 0);
    button.setOnClickListener(click);
    bar.addView(button, new LinearLayout.LayoutParams(
        LinearLayout.LayoutParams.WRAP_CONTENT, dp(44)));
    return button;
  }

  private void applyCollapsedState() {
    int vis = collapsed ? View.GONE : View.VISIBLE;
    for (View v : navButtons) {
      v.setVisibility(vis);
    }
    toggleButton.setText(collapsed ? "\u2039" : "\u203a");
  }

  private int dp(int value) {
    return Math.round(value * getResources().getDisplayMetrics().density);
  }

  @Override
  public void onAccessibilityEvent(AccessibilityEvent event) {}

  @Override
  public void onInterrupt() {}

  @Override
  public void onDestroy() {
    if (bar != null && windows != null) {
      try {
        windows.removeView(bar);
      } catch (RuntimeException ignored) {}
    }
    if (instance == this) instance = null;
    super.onDestroy();
  }
}
