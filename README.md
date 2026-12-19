# BAKUGUESSER

## Windows-da işə salmaq

1. Python 3.10 və ya daha yenisini quraşdırın.
2. Bu qovluqda terminal açın.
3. Aşağıdakı əmrləri icra edin:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python seed.py
python app.py
```

Brauzerdə `http://127.0.0.1:5000` ünvanını açın. `run.bat` faylı da eyni prosesi avtomatlaşdırır.

## Gunicorn ilə işə salmaq

Gunicorn konfiqurasiyası `Procfile`-da saxlanılıb. Gunicorn əsasən Linux serverlərində istifadə olunur; Windows-da lokal test üçün `requirements.txt` quraşdırın və `python app.py` işlədin. Linux serverində `pip install -r requirements-server.txt` sonra `gunicorn app:app` əmri ilə başlada bilərsiniz. `requirements-server.txt` Flask ilə yanaşı Gunicorn-u da quraşdırır.

## Şəkil əlavə etmək

1. Yeni şəkli `static/photos/` qovluğuna yerləşdirin.
2. `photos.csv` faylına yeni sətir əlavə edin. Sütunlar: `image_file,title,year,lat,lng,place_name,credit,source_url,license`.
3. `python seed.py` işlədin. Eyni `image_file` varsa, onun metadata-sı yenilənir.
4. Yalnız bütün məlumatları yenidən yükləmək lazım olduqda `python seed.py --reset` işlədin.

`photo_import_template.csv` yeni qeyd üçün nümunədir. İl, koordinat, müəllif və lisenziyanı etibarlı mənbədən yoxlayın; təxminləri fakt kimi daxil etməyin. Mövcud 28 şəklin məlumatlarının bir hissəsi ilkin layihədə təxmini kimi qeyd olunub.

## Oyun rejimləri

- **Play:** təsadüfi 5 raund, vaxt limiti seçimi ilə.
- **Daily:** tarixə əsaslanan gündəlik raundlar.
- **Archive:** təqvimdən əvvəlki günləri açır.
- **Friend Challenge:** oyun linkini paylaşmaq üçün səhifə.

Xəritə Leaflet və OpenStreetMap istifadə edir, buna görə xəritə plitələri üçün internet bağlantısı lazımdır.
