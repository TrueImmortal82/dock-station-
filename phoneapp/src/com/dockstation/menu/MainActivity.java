package com.dockstation.menu;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Bundle;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Отдельная оболочка меню дока: один WebView вместо вкладки Chrome. */
public class MainActivity extends Activity {
    private static final String URL = "http://127.0.0.1:8765/";
    private static final String URL_HOME = "http://127.0.0.1:8765/home.html";
    private static final String URL_DESKTOP = "http://127.0.0.1:8765/desktop";
    private static final String RELOAD = "com.dockstation.menu.RELOAD";

    private WebView web;
    private String page = "apps";
    private String shown = "";

    private final BroadcastReceiver reloadReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            // Переключатели плиток меняют именно меню — возвращаем его на передний план.
            page = "apps";
            shown = "apps";
            web.loadUrl(URL + "?v=" + System.currentTimeMillis());
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().setFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN,
                             WindowManager.LayoutParams.FLAG_FULLSCREEN);

        web = new WebView(this);
        web.setBackgroundColor(0xFF10131A);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);
        settings.setDomStorageEnabled(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView view, int code, String description,
                                        String failingUrl) {
                // Если сервер не ответил, следующий клик должен повторить загрузку.
                shown = "";
            }
        });
        setContentView(web);
        handleIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIntent(intent);
    }

    /** Кнопки «Домой», «Приложения» и «Рабочий стол» меняют страницу внутри одного WebView. */
    private void handleIntent(Intent intent) {
        String requested = intent.getStringExtra("page");
        if ("home".equals(requested)) {
            page = "home";
        } else if ("apps".equals(requested)) {
            page = "apps";
        } else if ("desktop".equals(requested)) {
            page = "desktop";
        }
        // Повторное нажатие той же кнопки не должно дёргать сеть и мигать страницей.
        if (page.equals(shown)) {
            return;
        }
        shown = page;
        String base;
        if ("home".equals(page)) base = URL_HOME;
        else if ("desktop".equals(page)) base = URL_DESKTOP;
        else base = URL;
        web.loadUrl(base + "?v=" + System.currentTimeMillis());
    }

    @Override
    protected void onResume() {
        super.onResume();
        IntentFilter filter = new IntentFilter(RELOAD);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(reloadReceiver, filter, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(reloadReceiver, filter);
        }
    }

    @Override
    protected void onPause() {
        unregisterReceiver(reloadReceiver);
        super.onPause();
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
