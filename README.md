# TIMEGUESSER - qurulum

## İşə salma (Windows)
Ən asan yol: `run.bat` faylına iki dəfə klikləyin (venv yaradır, paketləri qurur, bazanı doldurur, serveri açır).

Və ya əl ilə:

    cd flask_project
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python seed.py
    python app.py

Brauzerdə açın: http://127.0.0.1:5000
(Mac/Linux: `./run.sh` və ya `source venv/bin/activate`)

Qeyd: xəritə (Leaflet + OpenStreetMap) internet tələb edir.

## Öz şəkillərinizi əlavə etmək
1. Şəkil faylını `static/photos/` qovluğuna qoyun.
2. `photos.csv` faylına sətir əlavə edin:
   image_file, title, year (çəkilmə ili), lat, lng (çəkilmə yeri), place_name, credit, source_url, license
3. Bazanı yeniləyin:
   - `python seed.py`           -> yeniləri əlavə edir
   - `python seed.py --reset`   -> köhnə şəkilləri silib CSV-dən yenidən yükləyir

Hazırda bazada 28 real tarixi Bakı şəkli var (static/photos/baku_01.jpg ... baku_28.jpg).
İl və koordinatlar təxmini qiymətləndirilib - dəqiq bilirsinizsə `photos.csv`-də düzəldib `python seed.py --reset` işlədin.
Koordinatları Google Maps-də yerə sağ klik edərək tapa bilərsiniz.
Şəkilləri götürərkən lisenziyanı yoxlayın (Wikimedia Commons, Library of Congress, NASA və s.).

## Necə işləyir
- Play: təsadüfi 5 raund, istəyə görə hər raund üçün vaxt limiti
- Daily: hər gün hamı üçün eyni 5 şəkil (tarixə görə seçilir)
- Archive: təqvimdə köhnə günə klik -> /Daily.Html?date=YYYY-MM-DD
- Xal: raund başına maksimum 10 000 (5 000 yer + 5 000 il)
- Cavablar yalnız guess göndərildikdən sonra serverdən gəlir (brauzerdə görünmür)


## Xal miqyası
Bütün şəkillər Bakıdadır, ona görə `app.py`-də `LOCATION_SCALE_KM = 2.0` (şəhər miqyası) qoyulub və xəritə Bakıdan başlayır
(`static/img/js/play.js` -> `MAP_START`). Dünyanın müxtəlif yerlərindən şəkil əlavə etsəniz, `LOCATION_SCALE_KM = 1500` və `MAP_START = {center:[20,0], zoom:2}` edin.
