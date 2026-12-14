package pl.ciaofocca.gotowe;
import android.app.Activity;
import android.os.Bundle;
import android.webkit.*;
import android.view.WindowManager;
public class MainActivity extends Activity {
 WebView w;
 public void onCreate(Bundle b){super.onCreate(b);getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);w=new WebView(this);setContentView(w);w.getSettings().setJavaScriptEnabled(true);w.getSettings().setDomStorageEnabled(true);CookieManager.getInstance().setAcceptCookie(true);w.setWebViewClient(new WebViewClient(){public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return !"ciaofocca-powiadomienia-test.onrender.com".equals(r.getUrl().getHost())||!"https".equals(r.getUrl().getScheme());}public void onPageFinished(WebView v,String url){CookieManager.getInstance().flush();}});if(b==null||w.restoreState(b)==null)w.loadUrl("https://ciaofocca-powiadomienia-test.onrender.com/");}
 protected void onSaveInstanceState(Bundle b){w.saveState(b);super.onSaveInstanceState(b);}
 public void onBackPressed(){if(w.canGoBack())w.goBack();else super.onBackPressed();}
}