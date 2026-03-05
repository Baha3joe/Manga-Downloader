import customtkinter as ctk
import cloudscraper
from bs4 import BeautifulSoup
import threading, os, warnings, io, subprocess, time
from tqdm import tqdm
from PIL import Image

warnings.filterwarnings("ignore")

class JoeMangaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Joe's God-Tier TikTok Editor V6.5 🎥")
        self.geometry("620x850")
        self.create_new_scraper()
        self.last_path = "" 

        # --- FULL WINDOW SCROLL ---
        self.main_scroll = ctk.CTkScrollableFrame(self, width=600, height=830)
        self.main_scroll.pack(padx=10, pady=10, fill="both", expand=True)

        # 1. SEARCH SECTION
        ctk.CTkLabel(self.main_scroll, text="1. MANGA SEARCH", font=("Arial", 16, "bold")).pack(pady=10)
        self.site_var = ctk.StringVar(value="Toonily")
        self.site_dropdown = ctk.CTkOptionMenu(self.main_scroll, values=["Toonily", "Hiperdex", "Manga18", "AdultWebtoon"], variable=self.site_var)
        self.site_dropdown.pack(pady=5)

        self.entry = ctk.CTkEntry(self.main_scroll, width=400, placeholder_text="Enter manga-slug-here")
        self.entry.pack(pady=5)
        
        btn_frame = ctk.CTkFrame(self.main_scroll, fg_color="transparent")
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="SEARCH 🔍", width=120, command=self.search_manga).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="RESET 🔄", width=100, fg_color="#d35400", command=self.reset_app).pack(side="left", padx=5)

        self.result_frame = ctk.CTkScrollableFrame(self.main_scroll, width=520, height=200, label_text="Select Chapters")
        self.result_frame.pack(pady=10)
        self.chapter_boxes = []

        ctk.CTkButton(self.main_scroll, text="SELECT ALL ✅", fg_color="gray", command=self.toggle_select_all).pack(pady=5)

        # 📥 DOWNLOAD BUTTON
        self.dl_btn = ctk.CTkButton(self.main_scroll, text="DOWNLOAD IMAGES 📥", fg_color="green", hover_color="#1b5e20", height=55, font=("Arial", 14, "bold"), command=self.start_download_thread)
        self.dl_btn.pack(pady=20)

        self.progress_bar = ctk.CTkProgressBar(self.main_scroll, width=450)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=5)

        # 🎞️ GOD-TIER VIDEO SECTION
        ctk.CTkLabel(self.main_scroll, text="2. GOD-TIER TIKTOK EDITOR", font=("Arial", 16, "bold")).pack(pady=(30, 10))
        video_ui = ctk.CTkFrame(self.main_scroll)
        video_ui.pack(pady=10, padx=20, fill="x")

        ctk.CTkLabel(video_ui, text="Slide Speed (0.5 = Fast, 1.5 = Slow)").pack(pady=5)
        self.speed_slider = ctk.CTkSlider(video_ui, from_=0.3, to=2.0)
        self.speed_slider.set(0.7)
        self.speed_slider.pack(pady=5, padx=20)

        self.vid_btn = ctk.CTkButton(self.main_scroll, text="GENERATE GOD-TIER VIDEO 🎬", fg_color="#8e44ad", hover_color="#6c3483", height=50, font=("Arial", 14, "bold"), command=self.start_video_thread)
        self.vid_btn.pack(pady=20)

        # LOGS
        self.debug_box = ctk.CTkTextbox(self.main_scroll, width=520, height=120, font=("Consolas", 11))
        self.debug_box.pack(pady=20)

    def log(self, msg):
        self.debug_box.insert("end", f"> {msg}\n")
        self.debug_box.see("end")

    def create_new_scraper(self):
        self.scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})

    def reset_app(self):
        for w in self.result_frame.winfo_children(): w.destroy()
        self.chapter_boxes = []
        self.progress_bar.set(0)
        self.debug_box.delete("1.0", "end")
        self.log("System Reset. 🧹")
        self.create_new_scraper()

    def search_manga(self):
        query = self.entry.get().strip().replace(" ", "-").lower()
        site = self.site_var.get()
        urls = {"Toonily": f"https://toonily.com/webtoon/{query}/", "Hiperdex": f"https://hiperdex.com/manga/{query}/", "Manga18": f"https://manga18.club/manhwa/{query}", "AdultWebtoon": f"https://adultwebtoon.com/manga/{query}/"}
        self.log(f"Searching {site}...")
        threading.Thread(target=self.fetch_chapters, args=(urls.get(site),)).start()

    def fetch_chapters(self, url):
        try:
            res = self.scraper.get(url, timeout=15)
            soup = BeautifulSoup(res.text, 'html.parser')
            links = soup.select('.wp-manga-chapter a') or soup.select('.chapter-link a') or soup.select('li.a-h a')
            for w in self.result_frame.winfo_children(): w.destroy()
            self.chapter_boxes = []
            if not links:
                self.log("Manga not found! ❌")
                return
            for link in links:
                cb = ctk.CTkCheckBox(self.result_frame, text=link.text.strip())
                cb.url = link.get('href')
                cb.pack(pady=2, anchor="w")
                self.chapter_boxes.append(cb)
            self.log(f"Found {len(links)} chapters. ✅")
        except: self.log("Connection Error. 🌐")

    def toggle_select_all(self):
        if not self.chapter_boxes: return
        val = 0 if self.chapter_boxes[0].get() == 1 else 1
        for cb in self.chapter_boxes: cb.select() if val else cb.deselect()

    def start_download_thread(self):
        self.progress_bar.set(0)
        threading.Thread(target=self.download_logic).start()

    def download_logic(self):
        selected = [cb for cb in self.chapter_boxes if cb.get() == 1]
        if not selected: return self.log("Pick chapters first! 🙄")
        manga_name = self.entry.get().strip()
        for idx, cb in enumerate(selected):
            ch_name, ch_url = cb.cget("text"), cb.url
            folder = os.path.join("downloads", manga_name, ch_name)
            os.makedirs(folder, exist_ok=True)
            self.last_path = folder
            res = self.scraper.get(ch_url, headers={'Referer': ch_url})
            soup = BeautifulSoup(res.text, 'html.parser')
            imgs = [img.get('data-src') or img.get('src') for img in soup.find_all('img')]
            valid = [i.strip() for i in imgs if i and 'http' in i and any(x in i for x in ['chapter', 'manga', 'wp-content'])]
            
            count = 0
            for link in tqdm(valid):
                try:
                    r = self.scraper.get(link, headers={'Referer': ch_url}, timeout=10)
                    image = Image.open(io.BytesIO(r.content)).convert("RGB")
                    w, h = image.size
                    slice_h = int(w * (16/9))
                    y = 0
                    while y < h:
                        image.crop((0, y, w, min(y + slice_h, h))).save(os.path.join(folder, f"{count:03}.jpg"), "JPEG", quality=95)
                        y += slice_h
                        count += 1
                except: continue
            self.progress_bar.set((idx + 1) / len(selected))
        self.log(f"DONE! Path: {self.last_path}")
        os.startfile(self.last_path)

    def start_video_thread(self):
        threading.Thread(target=self.make_god_video).start()

    def make_god_video(self):
        if not self.last_path: return self.log("No images! 💀")
        self.log("🎬 GOD-TIER EDITING IN PROGRESS...")
        output = os.path.join(self.last_path, "tiktok_god_edit.mp4")
        
        # Grab images (limit to 30 for stability)
        images = sorted([f for f in os.listdir(self.last_path) if f.endswith('.jpg')])[:30]
        if len(images) < 2: return self.log("Need more images! 🛑")

        speed = self.speed_slider.get()
        trans_dur = 0.4
        inputs = "".join([f"-loop 1 -t {speed + trans_dur} -i \"{os.path.join(self.last_path, img)}\" " for img in images])
        
        filter_complex = ""
        for i in range(len(images)):
            filter_complex += f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v{i}];"
        
        last_v = "v0"
        offset = speed
        # PAGE SWIPE MOTIONS
        transitions = ['slideleft', 'slidedown', 'slideright', 'slideup']
        
        for i in range(1, len(images)):
            trans = transitions[i % 4]
            new_v = f"vnext{i}"
            filter_complex += f"[{last_v}][v{i}]xfade=transition={trans}:duration={trans_dur}:offset={offset}[{new_v}];"
            last_v = new_v
            offset += speed

        cmd = f'ffmpeg -y {inputs} -filter_complex "{filter_complex.rstrip(";")}" -map "[{last_v}]" -c:v libx264 -crf 18 -pix_fmt yuv420p -r 30 "{output}"'
        
        try:
            subprocess.run(cmd, shell=True, check=True)
            self.log("🔥 GOD-TIER VIDEO FINISHED!")
            os.startfile(output)
        except Exception as e: self.log(f"FFmpeg Error: {e} 🛑")

if __name__ == "__main__":
    JoeMangaApp().mainloop()