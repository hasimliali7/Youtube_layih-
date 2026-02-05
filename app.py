from flask import Flask, render_template, request, redirect
from database import get_db
import yt_dlp
import requests
import json
import re

app = Flask(__name__)

def get_video_data_final(url):
    ydl_opts = {
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsubs': True,
        'quiet': True,
        'no_warnings': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get('title', 'Naməlum Video')
            subtitles = info.get('subtitles') or info.get('automatic_captions')
            
            if subtitles:
                for lang in ['az', 'tr', 'en']:
                    if lang in subtitles:
                        sub_info = next((f for f in subtitles[lang] if f.get('ext') == 'json'), subtitles[lang][-1])
                        response = requests.get(sub_info['url'])
                        
                        if "<html>" in response.text.lower() or "sorry" in response.text.lower():
                            continue
                            
                        content = response.text
                        if sub_info['url'].endswith('.json') or content.strip().startswith('{'):
                            data = json.loads(content)
                            lines = [s['utf8'] for e in data.get('events', []) if 'segs' in e for s in e['segs'] if 'utf8' in s]
                            clean_text = " ".join(lines)
                        else:
                            text = re.sub(r'\d{2}:\d{2}:.*?\n', '', content)
                            text = re.sub(r'<[^>]*>', '', text)
                            clean_text = " ".join([l.strip() for l in text.split('\n') if l.strip() and not l.strip().isdigit() and 'WEBVTT' not in l])
                        
                        if len(clean_text) > 100:
                            return {"title": title, "url": url, "text": clean_text}
    except Exception as e:
        print(f"❌ Xəta: {e}")
    return None

@app.route('/')
def index():
    db = get_db()
    query = request.args.get('q', '').strip()
    results = []
    if query and db is not None:
        results = list(db.videolar.find({"text": {"$regex": query, "$options": "i"}}))
        print(f"🔍 Axtarış: {query} | Nəticə: {len(results)}")
    return render_template('index.html', results=results, query=query)

@app.route('/add', methods=['POST'])
def add_video():
    url = request.form.get('url')
    db = get_db()
    if url and db is not None:
        data = get_video_data_final(url)
        if data:
            db.videolar.update_one({"url": url}, {"$set": data}, upsert=True)
            print(f"✅ BAZAYA YAZILDI: {data['title']}")
        else:
            print("❌ Düzgün altyazı tapılmadı.")
    return redirect('/')

@app.route('/clear')
def clear_db():
    db = get_db()
    if db is not None:
        db.videolar.delete_many({})
        return "Baza tamamilə təmizləndi! İndi ana səhifəyə qayıdıb videoları yenidən əlavə edin."
    return "Xəta baş verdi."

if __name__ == "__main__":
    app.run(debug=True)