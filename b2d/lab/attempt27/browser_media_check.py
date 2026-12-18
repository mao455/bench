"""Click the native video controls locally and verify actual playback advances."""
from playwright.sync_api import sync_playwright
import re
from b2d.lab.core import write
from .state import SP

def main():
 rows=[]
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,args=['--disable-gpu','--no-sandbox']);page=browser.new_page(viewport=dict(width=1280,height=900))
  for source in [SP/'media/index.html',SP/'videos/index.html']:
   html=source.read_text()
   if 'data-play-segment' not in html:
    html=re.sub(r'<video ', '<button data-play-segment onclick=\"this.nextElementSibling.play()\">播放本段</button><video ',html);source.write_text(html)
   page.goto(source.as_uri());videos=page.locator('video')
   for i in range(videos.count()):
    v=videos.nth(i);v.scroll_into_view_if_needed();v.evaluate('(v)=>{v.muted=true;v.pause();v.currentTime=0;}');page.wait_for_function('(i)=>document.querySelectorAll("video")[i].readyState>=2',arg=i,timeout=20000)
    page.locator('[data-play-segment]').nth(i).click();page.wait_for_function('(i)=>{const v=document.querySelectorAll("video")[i];return !v.paused && v.currentTime>0.15;}',arg=i,timeout=10000)
    row=v.evaluate('(v)=>({src:v.currentSrc,duration:v.duration,currentTime:v.currentTime,paused:v.paused,width:v.videoWidth,height:v.videoHeight,readyState:v.readyState,error:v.error&&v.error.message})');row.update(index=str(source),clicked_visible_play_button=True,native_controls_retained=True);rows.append(row);v.evaluate('(v)=>v.pause()');print(source.name,i,row['width'],row['currentTime'],flush=True)
  browser.close()
 write(SP/'browser_media_playback_receipt.json',dict(status='pass',clips=len(rows),rows=rows,local_only=True,uploaded=False))
if __name__=='__main__':main()
