#!/usr/bin/env python3
import hashlib,json,os,pathlib,re,subprocess,sys,time,zipfile,io
from datetime import date,timedelta
from PIL import Image, ImageOps, UnidentifiedImageError
import requests
ROOT=pathlib.Path("."); IN=ROOT/"incoming"; STATE=ROOT/"shorts_state.json"; VIDEO=ROOT/"daily_short.mp4"; AUDIO=ROOT/"daily_short_audio.mp3"
CF_ACCOUNT=os.getenv("CLOUDFLARE_ACCOUNT_ID","").strip(); CF_TOKEN=os.getenv("CLOUDFLARE_API_TOKEN","").strip()
CID=os.getenv("YOUTUBE_CLIENT_ID","").strip(); CSEC=os.getenv("YOUTUBE_CLIENT_SECRET","").strip(); REFRESH=os.getenv("YOUTUBE_REFRESH_TOKEN","").strip()
def run(args,env=None): subprocess.run(args,check=True,env=env)
def duration(p):
 return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(p)],text=True).strip())
def stop(msg): raise SystemExit(msg)

IMAGE_INBOX=ROOT/"incoming_images"
IMAGE_STOCK=ROOT/"short_image_stock"
IMAGE_EXTS={".jpg",".jpeg",".png",".webp"}

def import_image_zips():
 IMAGE_INBOX.mkdir(exist_ok=True); IMAGE_STOCK.mkdir(exist_ok=True)
 imported=0; skipped=0
 archives=sorted(IMAGE_INBOX.glob("*.zip"))
 for archive in archives:
  print("IMPORTING IMAGE ZIP:",archive.name)
  try:
   with zipfile.ZipFile(archive) as zf:
    infos=[i for i in zf.infolist() if not i.is_dir() and pathlib.PurePosixPath(i.filename).suffix.lower() in IMAGE_EXTS]
    if len(infos)>500: stop(f"{archive.name} contains more than 500 image files; split the ZIP into smaller archives.")
    if sum(i.file_size for i in infos)>500*1024*1024: stop(f"{archive.name} expands beyond 500 MB; split the ZIP into smaller archives.")
    for info in infos:
     if info.file_size<=0 or info.file_size>50*1024*1024:
      skipped+=1; print("SKIP invalid/oversized image:",info.filename); continue
     try:
      raw=zf.read(info); digest=hashlib.sha256(raw).hexdigest()
      if any(p.name.startswith(digest+"_") for p in IMAGE_STOCK.iterdir() if p.is_file()):
       skipped+=1; continue
      with Image.open(io.BytesIO(raw)) as im: im.verify()
      dest=IMAGE_STOCK/(digest+"_"+pathlib.Path(info.filename).name[:80])
      dest.write_bytes(raw); imported+=1
     except (UnidentifiedImageError,OSError,ValueError,RuntimeError,zipfile.BadZipFile) as exc:
      skipped+=1; print("SKIP invalid image:",info.filename,str(exc)[:160])
  except (zipfile.BadZipFile,OSError) as exc:
   stop(f"Cannot read {archive.name}: {exc}. ZIP retained; MP3 retained.")
 print("ZIP IMPORT COMPLETE: added",imported,"images; skipped",skipped)
 return archives

def prepare_short_scenes(selected_images):
 for n,path in enumerate(selected_images,1):
  try:
   with Image.open(path) as source:
    frame=ImageOps.exif_transpose(source).convert("RGB")
    frame=ImageOps.fit(frame,(1080,1920),method=Image.Resampling.LANCZOS,centering=(0.5,0.5))
    frame.save(ROOT/("shot"+str(n)+".jpg"),"JPEG",quality=94,optimize=True)
  except Exception as exc:
   stop(f"Could not prepare stock image {path.name}: {exc}; MP3 and stock retained.")
  print("PREPARED SHORT IMAGE",n,":",path.name)

def load_state():
 if not STATE.exists(): return {"processed":{},"next_reference_index":0}
 try: return json.loads(STATE.read_text(encoding="utf-8"))
 except Exception: stop("shorts_state.json is invalid; refusing to reset reference rotation.")
def ai(prompt):
 if not CF_ACCOUNT or not CF_TOKEN:
  print("Cloudflare text metadata unavailable; using truthful filename-based metadata.")
  return ""
 errors=[]
 for model in ["@cf/google/gemma-4-26b-a4b-it","@cf/qwen/qwen3.8-27b"]:
  url=f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{model}"
  for attempt in range(2):
   try:
    r=requests.post(url,headers={"Authorization":"Bearer "+CF_TOKEN},json={"messages":[{"role":"system","content":"Return accurate Hindi devotional YouTube metadata as valid JSON. Do not invent song contents or use unrelated trends."},{"role":"user","content":prompt}],"max_tokens":1200,"temperature":0.3},timeout=120)
    print("FREE AI",model,"HTTP",r.status_code)
    if r.status_code==200:
     payload=r.json()
     result=payload.get("result") or {}
     out=result.get("response") or result.get("output") or result.get("text") or ""
     if isinstance(out,list):
      out=" ".join(str(x.get("text","") if isinstance(x,dict) else x) for x in out)
     if not out and isinstance(result.get("choices"),list) and result["choices"]:
      out=result["choices"][0].get("message",{}).get("content","")
     if str(out).strip():
      print("FREE AI METADATA TEXT RECEIVED:",len(str(out)))
      return str(out).strip()
     errors.append(f"{model}: HTTP 200 but response text was empty (result keys: {','.join(result.keys())})")
    else:
     errors.append(f"{model} HTTP {r.status_code}: {r.text[:250]}")
     if r.status_code in (402,429) or ("daily" in r.text.lower() and "neuron" in r.text.lower()):
      print("Cloudflare text quota unavailable; falling back to filename-based metadata. AI Horde images remain independent.")
      return ""
     if r.status_code not in (408,425,500,502,503,504):break
   except SystemExit: raise
   except Exception as e: errors.append(f"{model}: {e}")
   if attempt<1:time.sleep(8)
 print("AI METADATA UNAVAILABLE; using truthful filename-based metadata. "+" | ".join(errors[-4:]))
 return ""
def token():
 if not all([CID,CSEC,REFRESH]):stop("YouTube OAuth secrets missing; MP3 retained.")
 r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":CID,"client_secret":CSEC,"refresh_token":REFRESH,"grant_type":"refresh_token"},timeout=30)
 if r.status_code!=200:
  if "invalid_grant" in r.text:stop("YouTube refresh token expired/revoked (invalid_grant). Re-authorize OAuth and update YOUTUBE_REFRESH_TOKEN. MP3 retained.")
  stop(f"YouTube OAuth failed HTTP {r.status_code}; MP3 retained.")
 return r.json()["access_token"]
def existing_video(tok,fp):
 h={"Authorization":"Bearer "+tok}
 c=requests.get("https://www.googleapis.com/youtube/v3/channels",params={"part":"contentDetails","mine":"true"},headers=h,timeout=30)
 # Channel/playlist lookup needs youtube.readonly, which may not be present
 # on an upload-only OAuth token. Do not block a valid upload on that check.
 if c.status_code==403:
  print("YouTube duplicate lookup unavailable (403; youtube.readonly scope missing). Proceeding with upload; upload itself still requires confirmation.")
  return None
 c.raise_for_status()
 items=c.json().get("items",[])
 if not items:return None
 plid=items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
 p=requests.get("https://www.googleapis.com/youtube/v3/playlistItems",params={"part":"contentDetails","playlistId":plid,"maxResults":50},headers=h,timeout=30)
 if p.status_code==403:
  print("YouTube uploads-playlist lookup unavailable (403). Proceeding with upload.")
  return None
 p.raise_for_status()
 ids=[x["contentDetails"]["videoId"] for x in p.json().get("items",[])]
 for i in range(0,len(ids),50):
  v=requests.get("https://www.googleapis.com/youtube/v3/videos",params={"part":"snippet","id":",".join(ids[i:i+50])},headers=h,timeout=30)
  if v.status_code==403:
   print("YouTube video lookup unavailable (403). Proceeding with upload.")
   return None
  v.raise_for_status()
  for x in v.json().get("items",[]):
   if f"source-sha256:{fp}" in x.get("snippet",{}).get("description",""):return x["id"]
 return None
def normalize_video_tags(raw_tags):
 # Curated terms are always preferred; generated/search phrases are optional.
 fixed = [
  "धन निरंकार जी", "निरंकारी मिशन", "निरंकारी भजन", "निरंकारी",
  "सत्संग", "सद्गुरु माता जी", "भक्ति गीत", "आध्यात्मिक विचार",
  "Nirankari Mission", "Dhan Nirankar Ji", "Nirankari Bhajan"
 ]
 tags=[]; seen=set(); used=0
 for raw in fixed + (raw_tags if isinstance(raw_tags,list) else []):
  tag=re.sub(r"[^\u0900-\u097F\w\s\-']", " ", str(raw), flags=re.UNICODE)
  tag=" ".join(tag.split()).strip()
  words=tag.split()
  if not tag or len(tag)>80 or (len(words)>=3 and sum(len(w)==1 for w in words)/len(words)>0.45):
   continue
  key=tag.casefold()
  if key in seen: continue
  units=len(tag.encode("utf-16-le"))//2
  extra=units+(1 if tags else 0)
  if used+extra>450: continue
  tags.append(tag); seen.add(key); used+=extra
 print("SHORT TAG COUNT:",len(tags),"UTF16 UNITS:",used,"/ 450")
 print("SHORT TAGS:",tags)
 return tags

def upload(tok,meta):
 h={"Authorization":"Bearer "+tok,"Content-Type":"application/json"}
 r=requests.post("https://www.googleapis.com/upload/youtube/v3/videos",params={"uploadType":"resumable","part":"snippet,status"},headers=h,json={"snippet":{"title":meta["title"][:100],"description":meta["description"][:4900],"tags":normalize_video_tags(meta.get("tags", [])),"categoryId":"22","defaultLanguage":"hi"},"status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}},timeout=45)
 if not r.ok:stop(f"YouTube upload initialization failed HTTP {r.status_code}; MP3 retained.")
 loc=r.headers.get("Location")
 if not loc:stop("YouTube resumable upload URL missing; MP3 retained.")
 with VIDEO.open("rb") as f:q=requests.put(loc,data=f,headers={"Content-Type":"video/mp4"},timeout=900)
 q.raise_for_status();return q.json()["id"]
def main():
 files=sorted([p for p in IN.glob("*.mp3") if p.is_file()])
 state=load_state(); selected=None; fp=None
 for p in files:
  digest=hashlib.sha256(p.read_bytes()).hexdigest()
  if digest not in state.get("processed",{}):selected=p;fp=digest;break
 if selected is None:stop("NO_PENDING_MP3: incoming/ contains no unprocessed .mp3 file. Add one MP3 to incoming/ and rerun this workflow. Nothing was uploaded; no files were deleted.")
 total=duration(selected)
 if total<30:stop(f"{selected.name} is {total:.1f}s (<30s); retained. Need at least 30 seconds for a Short.")
 if total>180:stop(f"{selected.name} is {total:.1f}s (>180s). One YouTube Short can be at most 3 minutes; MP3 retained without trimming. Split it into multiple parts or use the Long Sakhi workflow.")
 clip=total
 archives=import_image_zips()
 stock=sorted([p for p in IMAGE_STOCK.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
 if len(stock)<6:
  stop(f"SHORT IMAGE STOCK LOW: {len(stock)} usable images available; 6 are needed for this Short. Upload a ZIP containing at least {6-len(stock)} more images to incoming_images/. MP3 and existing stock retained.")
 used_images=stock[:6]
 print("ONE MP3",selected.name,"clip",clip,"; using six stock images:",[p.name for p in used_images])
 run(["ffmpeg","-y","-i",str(selected),"-t",str(clip),"-vn","-af",f"afade=t=in:st=0:d=0.35,afade=t=out:st={max(0,clip-0.45)}:d=0.45","-c:a","libmp3lame","-b:a","192k",str(AUDIO)])
 prepare_short_scenes(used_images)
 scene_count=len(used_images)
 for n in range(1,scene_count+1):
  shot=ROOT/("shot"+str(n)+".jpg")
  if not shot.exists():stop("Background scene "+str(n)+"/"+str(scene_count)+" missing; MP3 retained.")
  dims=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=s=x:p=0",str(shot)],text=True).strip()
  if dims!="1080x1920":stop("Generated scene "+str(n)+" dimensions wrong: "+dims)
 # Six distinct landscapes with gentle 0.6s crossfades; the approved Mata Ji
 # reference remains the same untouched cutout in every generated scene.
 transition=0.6
 segment=(clip+(scene_count-1)*transition)/scene_count
 cmd=["ffmpeg","-y"]
 for n in range(1,scene_count+1):cmd += ["-loop","1","-t",f"{segment:.4f}","-i","shot"+str(n)+".jpg"]
 cmd += ["-i",str(AUDIO)]
 filters=[]
 for n in range(scene_count):
  filters.append(f"[{n}:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,settb=AVTB[v{n}]")
 last="v0"
 for n in range(1,scene_count):
  out="x"+str(n);offset=n*(segment-transition)
  filters.append(f"[{last}][v{n}]xfade=transition=fade:duration={transition}:offset={offset:.4f}[{out}]")
  last=out
 cmd += ["-filter_complex",";".join(filters),"-map",f"[{last}]","-map",str(scene_count)+":a","-t",str(clip),"-c:v","libx264","-preset","veryfast","-crf","18","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",str(VIDEO)]
 run(cmd)
 vdims=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=s=x:p=0",str(VIDEO)],text=True).strip()
 rendered_duration=duration(VIDEO)
 if vdims!="1080x1920" or abs(rendered_duration-clip)>1.0:stop(f"Rendered Short validation failed ({vdims}, audio {clip:.1f}s, video {rendered_duration:.1f}s); MP3 retained.")
 clue=re.sub(r"[_-]+"," ",selected.stem);clue=re.sub(r"\s+"," ",clue).strip()
 # Remove production-tool names and filename suffixes before metadata generation.
 clue=re.sub(r"(?i)\b(gemini|chatgpt|suno|udio|openai|mp3|audio|final|track|copy)\b"," ",clue)
 clue=re.sub(r"\(\s*\d+\s*\)|\[\s*\d+\s*\]|\b\d+\b"," ",clue)
 clue=re.sub(r"\s+"," ",clue).strip(" _-|")
 # Use the channel's already-authorized YouTube Analytics OAuth credentials.
 # Search terms are optional research: Analytics errors never block a Short.
 analytics_terms=[]
 analytics_ok=False
 try:
  if all([CID,CSEC,REFRESH]):
   ar=requests.post("https://oauth2.googleapis.com/token",data={"client_id":CID,"client_secret":CSEC,"refresh_token":REFRESH,"grant_type":"refresh_token"},timeout=30)
   ar.raise_for_status()
   analytics_token=ar.json()["access_token"]
   end_date=date.today()-timedelta(days=1)
   start_date=end_date-timedelta(days=27)
   report_response=requests.get("https://youtubeanalytics.googleapis.com/v2/reports",
    params={"ids":"channel==MINE","startDate":start_date.isoformat(),"endDate":end_date.isoformat(),
            "metrics":"views","dimensions":"insightTrafficSourceDetail",
            "filters":"insightTrafficSourceType==YT_SEARCH","sort":"-views","maxResults":"25"},
    headers={"Authorization":"Bearer "+analytics_token},timeout=45)
   report_response.raise_for_status()
   report=report_response.json()
   columns=[x.get("name","") for x in report.get("columnHeaders",[])]
   for row in report.get("rows",[]):
    item=dict(zip(columns,row))
    phrase=" ".join(str(item.get("insightTrafficSourceDetail","")).split()).strip()
    views=int(item.get("views",0) or 0)
    if phrase and len(phrase)<=80: analytics_terms.append({"phrase":phrase,"views":views})
   analytics_ok=True
   print("YOUTUBE ANALYTICS SEARCH TERMS:",len(analytics_terms),"period:",start_date,"to",end_date)
  else: print("YOUTUBE ANALYTICS OAUTH SECRETS MISSING; continuing with public search research.")
 except Exception as exc: print("YOUTUBE ANALYTICS SEARCH REPORT UNAVAILABLE:",str(exc)[:350])
 # YouTube autocomplete provides topic ideas; reject unrelated trends.
 # Free public search research: YouTube autocomplete and Google Trends India.
 suggestions=[]
 seeds=[clue,"निरंकारी भजन","धन निरंकार जी","निरंकारी सत्संग","सद्गुरु माता सुदीक्षा जी","भक्ति गीत","Nirankari Bhajan","Nirankari Mission"]
 for seed in list(dict.fromkeys([x for x in seeds if x])):
  try:
   sr=requests.get("https://suggestqueries.google.com/complete/search",params={"client":"firefox","ds":"yt","q":seed},timeout=15,headers={"User-Agent":"Mozilla/5.0"})
   sr.raise_for_status()
   suggestions.extend([str(x).strip() for x in sr.json()[1] if str(x).strip()])
  except Exception as exc:
   print("YouTube autocomplete unavailable for",seed,":",str(exc)[:140])
 suggestions=list(dict.fromkeys(suggestions))[:50]
 relevant_markers=("निरंकारी","निरंकार","धन निरंकार","साखी","सत्संग","भजन","भक्ति",
                   "nirankari","dhan nirankar","sakhi","satsang","bhajan","devotional")
 analytics_relevant=[x for x in analytics_terms if any(m.casefold() in x["phrase"].casefold() for m in relevant_markers)]
 analytics_relevant.sort(key=lambda x:x["views"],reverse=True)
 analytics_context="\\n".join(f'{x["phrase"]} ({x["views"]} views)' for x in analytics_relevant[:20])
 print("YOUTUBE ANALYTICS RELEVANT SEARCH PHRASES:",len(analytics_relevant))
 trends=[]
 try:
  tr=requests.get("https://trends.google.com/trending/rss?geo=IN",timeout=20,headers={"User-Agent":"Mozilla/5.0"})
  tr.raise_for_status()
  import xml.etree.ElementTree as ET
  root=ET.fromstring(tr.text)
  for item in root.findall(".//item"):
   node=item.find("title")
   if node is not None and node.text:
    term=node.text.strip()
    if re.search(r"(?i)nirankar|nirankari|bhajan|satsang|sant|guru|bhakti|devotional|सत्संग|निरंकार|निरंकारी|भजन|भक्ति|गुरु",term): trends.append(term)
 except Exception as exc:
  print("Google Trends India RSS unavailable:",str(exc)[:180])
 trend_context=("YouTube autocomplete public search suggestions:\\n"+"\\n".join(suggestions[:35])+
                "\\n\\nGoogle Trends India rising devotional searches (only use if relevant):\\n"+
                ("\\n".join(trends[:15]) if trends else "No matching devotional trend found; do not force unrelated trending terms."))
 print("SEO RESEARCH: YouTube Analytics available",analytics_ok,"; relevant channel search phrases",len(analytics_relevant),"; YouTube suggestions",len(suggestions),"; relevant Google Trends India topics",len(trends))
 raw=ai(f"""Generate metadata for a devotional Nirankari song Short. Filename/title clue: {clue}.
Channel YouTube Analytics search phrases from the last 28 complete days, ranked by actual channel search views (use only if genuinely relevant to this audio):\n{analytics_context if analytics_context else "No relevant channel search phrases available."}\nYouTube autocomplete suggestions to consider only when directly relevant: {trend_context}
Never force a trending keyword that does not fit the actual song. Do not invent lyrics, claims or song themes.
Return JSON only: {{"title":"Hindi-first title <=70 chars","description":"Hindi description with relevant hashtags","tags":["relevant tags"]}}""")
 meta=None
 if raw:
  # Accept plain JSON, fenced JSON, or a short surrounding explanation.
  cleaned=re.sub(r"^\s*```(?:json)?|\s*```\s*$","",raw.strip(),flags=re.I)
  match=re.search(r"\{[\s\S]*\}",cleaned)
  if match:
   try:meta=json.loads(match.group(0))
   except Exception as exc:print("AI metadata JSON parse warning:",str(exc)[:160])
 if not isinstance(meta,dict):
  print("Using deterministic filename-based SEO metadata; no song details invented.")
  title="धन निरंकार जी 🙏 | निरंकारी भक्ति गीत"
  desc=("धन निरंकार जी 🙏\n\nनिरंकारी भक्ति और आध्यात्मिक भाव से जुड़ा यह Short संगत के लिए प्रस्तुत है।\n"
        "सुनें, मनन करें और अपने प्रियजनों के साथ साझा करें।\n\n"
        "#धननिरंकारजी #निरंकारी #निरंकारीभजन #भक्ति #सत्संग")
  tags=["धन निरंकार जी","निरंकारी मिशन","निरंकारी भजन","निरंकारी","सत्संग","भक्ति गीत","Nirankari Mission","Dhan Nirankar Ji","Nirankari Bhajan"]
 else:
  title=re.sub(r"(?i)\b(gemini|chatgpt|suno|udio|openai|mp3|audio|final|track)\b"," ",str(meta.get("title",""))).strip()
  desc=re.sub(r"(?i)\b(gemini|chatgpt|suno|udio|openai|mp3|audio|final|track)\b"," ",str(meta.get("description",""))).strip()
  raw_tags=meta.get("tags",[])
  tags=[re.sub(r"(?i)\b(gemini|chatgpt|suno|udio|openai|mp3|audio|final|track)\b"," ",str(x)).strip() for x in raw_tags if str(x).strip()] if isinstance(raw_tags,list) else []
  if not title or not desc:
   print("AI metadata fields incomplete; using filename-based metadata.")
   title="धन निरंकार जी 🙏 | निरंकारी भक्ति गीत"
   desc="धन निरंकार जी 🙏\n\nनिरंकारी भक्ति और आध्यात्मिक भाव से जुड़ा यह Short संगत के लिए प्रस्तुत है।\n\n#धननिरंकारजी #निरंकारी #भक्ति #सत्संग"
   tags=["धन निरंकार जी","निरंकारी भजन","भक्ति गीत","सत्संग"]
 title=re.sub(r"\s+"," ",title)[:70].strip()
 desc=(desc+f"\n\nsource-sha256:{fp}")[:4900]
 tok=token()
 vid=existing_video(tok,fp) or upload(tok,{"title":title,"description":desc,"tags":tags})
 state.setdefault("processed",{})[fp]={"file":selected.name,"video_id":vid}
 STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf-8")
 for image_path in used_images: image_path.unlink()
 for archive in archives:
  if archive.exists(): archive.unlink()
 selected.unlink()
 pathlib.Path("uploaded_video_links.txt").write_text(f"https://youtu.be/{vid}\n",encoding="utf-8")
 print("CONFIRMED UNLISTED:",f"https://youtu.be/{vid}","; used images, imported ZIPs and MP3 consumed only after confirmed upload.")
if __name__=="__main__":main()
