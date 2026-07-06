import pygame as py  # Pygame kütüphanesini 'py' kısaltmasıyla projeye dahil etmek için kullandım
import random  # Rastgele sayı üretmek için random kütüphanesini dahil ettim
import os  # Dosya ve klasör yollarıyla çalışmak için os kütüphanesini dahil ettim

py.init()  # Pygame'in tüm modüllerini başlattım

GENISLIK = 600  # Oyun penceresinin genişliğini 600 piksel olarak tanımladım
YUKSEKLIK = 800  # Oyun penceresinin yüksekliğini 800 piksel olarak tanımladım

ekran = py.display.set_mode((GENISLIK, YUKSEKLIK))  # Belirlediğim boyutlarda oyun penceresini oluşturdum
py.display.set_caption("Sonsuz Yol")  # Pencere başlığına oyunun adını yazdırdım

clock = py.time.Clock()  # FPS kontrolü için bir zaman nesnesi oluşturdum

klasor = os.path.dirname(os.path.abspath(__file__))  # Bu dosyanın bulunduğu klasörün tam yolunu aldım
SKOR_DOSYA = os.path.join(klasor, "skor.txt")  # Skor dosyasını da her zaman bu klasöre bağladım (yol hatasını önledim)


# GÖRSEL YÜKLEME YARDIMCISI
# Bir resim bulunamazsa oyunun çökmesi yerine, o resmin yerine renkli bir yedek kutu çizilir.
# Böylece oyun her koşulda açılır; eksik dosyayı da hemen görürsün.
def resim_yukle(dosya, boyut, alpha=False, yedek_renk=(70, 70, 80)):
    yol = os.path.join(klasor, dosya)  # Resmin tam yolunu oluşturdum
    try:
        resim = py.image.load(yol)  # Resmi dosyadan yüklemeyi denedim
        resim = resim.convert_alpha() if alpha else resim.convert()  # convert ile çizimi hızlandırdım (daha akıcı FPS)
        return py.transform.scale(resim, boyut), True  # İstenen boyuta ölçekleyip döndürdüm
    except (py.error, FileNotFoundError):  # Dosya yoksa ya da bozuksa
        yedek = py.Surface(boyut, py.SRCALPHA if alpha else 0)  # Aynı boyutta boş bir yüzey oluşturdum
        yedek.fill(yedek_renk)  # Yüzeyi belirtilen renkle doldurdum
        py.draw.rect(yedek, (240, 240, 240), yedek.get_rect(), 3)  # Görünür olması için etrafına çerçeve çizdim
        return yedek, False  # Yedek yüzeyi ve "yüklenemedi" bilgisini döndürdüm


# RESİMLER
menu_resim, menu_var = resim_yukle("menu.png", (GENISLIK, YUKSEKLIK), yedek_renk=(20, 30, 55))  # Ana menü arka planı
gameover_resim, gameover_var = resim_yukle("gameover.png", (GENISLIK, YUKSEKLIK), yedek_renk=(55, 20, 25))  # Oyun bitti ekranı
yol_resim, _ = resim_yukle("yol.png", (GENISLIK, YUKSEKLIK), yedek_renk=(45, 45, 50))  # Kayan yol arka planı

oyuncu_resim, _ = resim_yukle("oyuncu.png", (120, 170), alpha=True, yedek_renk=(40, 160, 220))  # Oyuncu aracı

# Her düşman tipini; resmi, çarpışma kutusu (hitbox) ölçüleri ve yedek rengiyle tek bir sözlükte topladım.
# Böylece uzun uzun tekrar eden if/elif zincirlerinden kurtuldum, kod hem kısaldı hem okunaklı oldu.
# hitbox = (sol boşluk, üst boşluk, genişlik, yükseklik)
# NOT: Çarpışma kutuları resimdeki GÖRÜNEN araca oturacak şekilde dar tutuldu.
# (Resimlerin kenarında şeffaf boşluk olduğu için kutuyu genişletmek, araca değmeden
#  ölmene -"görünmez çarpışma"- yol açıyordu.) Güvenli koridor sorununu kutuları
# genişleterek değil, aşağıda şeritleri sıklaştırarak (4 şerit) çözdüm.
DUSMAN_TIPLERI = {
    "normal":  {"dosya": "dusman.png",  "hitbox": (38, 30, 44, 105), "renk": (200, 60, 60)},
    "pickup":  {"dosya": "pickup.png",  "hitbox": (35, 27, 50, 110), "renk": (210, 150, 40)},
    "polis":   {"dosya": "polis.png",   "hitbox": (37, 29, 46, 105), "renk": (40, 70, 200)},
    "minibus": {"dosya": "minibus.png", "hitbox": (35, 25, 50, 115), "renk": (150, 150, 160)},
    "itfaiye": {"dosya": "itfaiye.png", "hitbox": (34, 23, 52, 118), "renk": (200, 40, 40)},
    "tir":     {"dosya": "tir.png",     "hitbox": (33, 20, 54, 122), "renk": (90, 90, 100)},
}

# Her tipin resmini bir kez yükleyip sözlüğe geri yazdım
for tip, bilgi in DUSMAN_TIPLERI.items():
    bilgi["resim"], _ = resim_yukle(bilgi["dosya"], (120, 170), alpha=True, yedek_renk=bilgi["renk"])

TIP_LISTESI = list(DUSMAN_TIPLERI.keys())  # Rastgele seçim için tip isimlerini bir listeye aldım

font = py.font.SysFont("Arial", 28)  # Skor için orta boy font
kucuk_font = py.font.SysFont("Arial", 22)  # Yönerge yazıları için küçük font
buyuk_font = py.font.SysFont("Arial", 46, bold=True)  # Başlık / duraklatma yazısı için büyük font


# EN YÜKSEK SKORU OKU (dosya yoksa veya bozuksa güvenle 0 kabul et)
def en_yuksek_oku():
    try:
        with open(SKOR_DOSYA, "r") as f:  # Kayıtlı skor dosyasını açmayı denedim
            return int(f.read())  # İçindeki sayıyı okuyup döndürdüm
    except (FileNotFoundError, ValueError):  # Dosya yoksa ya da içi bozuksa
        return 0  # Rekoru sıfır kabul ettim


def en_yuksek_yaz(deger):
    try:
        with open(SKOR_DOSYA, "w") as f:  # Skor dosyasını yazmak için açtım
            f.write(str(deger))  # Yeni rekoru dosyaya yazdım
    except OSError:
        pass  # Yazma başarısız olsa bile oyunu çökertmedim


en_yuksek = en_yuksek_oku()  # Program başında kayıtlı rekoru okudum

YOL_SOL = 100  # Oyuncunun gidebileceği en sol sınır
YOL_SAG = 500  # Oyuncunun gidebileceği en sağ sınır
SERIT_X = [115, 198, 282, 365]  # Düşmanların doğabileceği DÖRT şeridin X koordinatları
# Not: 3 yerine 4 şerit kullandım. Şeritler birbirine yaklaşınca aralarındaki boşluk,
# oyuncunun sığamayacağı kadar daralıyor; böylece hiçbir yere park edip sonsuza kadar
# hayatta kalmak mümkün olmuyor. (Çarpışma kutularını genişletmeye gerek kalmadı.)
MIN_BOSLUK = 190  # Bir şeride yeni araç doğması için üstteki aracın en az bu kadar aşağıda olması gerekir


# ORTALANMIŞ YAZI ÇİZME YARDIMCISI
def yazi_ciz(metin, kullanilan_font, renk, y, golge=True):
    if golge:  # Okunurluğu artırmak için önce koyu bir gölge çizdim
        golge_yuzey = kullanilan_font.render(metin, True, (0, 0, 0))
        golge_dik = golge_yuzey.get_rect(center=(GENISLIK // 2 + 2, y + 2))
        ekran.blit(golge_yuzey, golge_dik)
    yuzey = kullanilan_font.render(metin, True, renk)  # Asıl yazıyı oluşturdum
    dik = yuzey.get_rect(center=(GENISLIK // 2, y))  # Yatayda ortaladım
    ekran.blit(yuzey, dik)  # Ekrana çizdim


flag = True  # Ana program döngüsünü kontrol eden bayrak
menu = True  # Menü ekranının açık olduğunu belirten bayrak

while flag:  # flag True olduğu sürece ana döngüyü çalıştırdım

    # ---------- MENÜ ----------
    while menu:  # menu True olduğu sürece menü ekranını gösterdim
        ekran.blit(menu_resim, (0, 0))  # Menü arka planını çizdim
        if not menu_var:  # Menü resmi yüklenemediyse yerine yazılı bir menü gösterdim
            yazi_ciz("SONSUZ YOL", buyuk_font, (255, 255, 255), 300)
            yazi_ciz("Baslamak icin ENTER", kucuk_font, (220, 220, 220), 400)
            yazi_ciz("Cikmak icin ESC", kucuk_font, (220, 220, 220), 440)
        py.display.update()  # Ekranı güncelleyip menüyü görünür yaptım

        for event in py.event.get():  # Menüdeki olayları tek tek kontrol ettim
            if event.type == py.QUIT:  # Pencere kapatıldıysa
                flag = False  # Ana döngüyü durdurdum
                menu = False  # Menü döngüsünü durdurdum
            if event.type == py.KEYDOWN:  # Bir tuşa basıldıysa
                if event.key == py.K_ESCAPE:  # ESC ise programdan çıktım
                    flag = False
                    menu = False
                if event.key == py.K_RETURN:  # ENTER ise oyuna geçtim
                    menu = False

    if not flag:  # Menüde çıkış istendiyse
        break  # Ana döngüyü kırdım

    # ---------- OYUN KURULUMU ----------
    oyuncu = py.Rect(240, 600, 120, 170)  # Oyuncu aracının dikdörtgenini oluşturdum

    velocity_x = 0  # Yatay hızı sıfırdan başlattım
    max_hiz = 10  # Ulaşılabilecek en yüksek yatay hız
    ivme = 0.5  # Tuşa basıldıkça hıza eklenen ivme
    surtunme = 0.90  # Tuş bırakınca hızı yavaşça sıfırlayan sürtünme

    dusmanlar = []  # Ekrandaki düşmanları tutan liste
    dusman_timer = 0  # Yeni düşman zamanlayıcısı
    dusman_hizi = 6  # Düşmanların (ve yolun) başlangıç hızı
    son_tipler = []  # Son çıkan araç tiplerini tutar; tekrarı azaltmak için kullanılır

    skor = 0  # Bu turun skoru

    yol1_y = 0  # Birinci yol resminin dikey konumu
    yol2_y = -YUKSEKLIK  # İkinci yol resmi, sonsuz kaydırma için bir boy yukarıda

    duraklat = False  # Oyunun duraklatılıp duraklatılmadığını tutan bayrak
    oynaniyor = True  # Oyun döngüsünü başlatan bayrak

    # ---------- OYUN DÖNGÜSÜ ----------
    while oynaniyor:  # Oyun sürdüğü sürece
        clock.tick(60)  # Oyunu 60 FPS ile sınırladım

        for event in py.event.get():  # Oyun içi olayları kontrol ettim
            if event.type == py.QUIT:  # Pencere kapatıldıysa
                if skor > en_yuksek:  # Çıkmadan önce rekoru güncelledim
                    en_yuksek = skor
                    en_yuksek_yaz(en_yuksek)
                oynaniyor = False
                flag = False
            if event.type == py.KEYDOWN and event.key == py.K_p:  # P tuşuyla oyunu duraklatıp devam ettirdim
                duraklat = not duraklat

        # Oyun duraklatıldıysa hiçbir şeyi güncellemeden sadece bilgi yazısı gösterdim
        if duraklat:
            yazi_ciz("DURAKLATILDI", buyuk_font, (255, 255, 255), YUKSEKLIK // 2 - 20)
            yazi_ciz("Devam icin P", kucuk_font, (220, 220, 220), YUKSEKLIK // 2 + 30)
            py.display.update()
            continue  # Döngünün geri kalanını atladım

        # ZORLUK: skor arttıkça hız artar ve düşmanlar sıklaşır (oyun giderek zorlaşır)
        dusman_hizi = min(6 + skor // 900, 14)  # Hız kademeli artar, en fazla 14
        spawn_araligi = max(50 - skor // 400, 22)  # Düşmanlar arası süre kısalır, en az 22 kare

        dusman_timer += 1  # Düşman zamanlayıcısını artırdım
        skor += 1  # Hayatta kalma puanını artırdım

        # OYUNCU HAREKETİ
        keys = py.key.get_pressed()  # Basılı tuşları aldım
        if keys[py.K_LEFT]:  # Sol ok basılıysa
            velocity_x -= ivme  # Sola ivme uyguladım
        if keys[py.K_RIGHT]:  # Sağ ok basılıysa
            velocity_x += ivme  # Sağa ivme uyguladım

        velocity_x *= surtunme  # Sürtünme ile hızı yavaşça azalttım
        velocity_x = max(-max_hiz, min(max_hiz, velocity_x))  # Hızı [-max_hiz, max_hiz] aralığında sınırladım

        oyuncu.x += velocity_x  # Oyuncunun X konumunu hıza göre güncelledim

        if oyuncu.x < YOL_SOL:  # Sol sınırın dışına çıktıysa
            oyuncu.x = YOL_SOL  # Sol sınıra yapıştırdım
            velocity_x = 0  # Hızı sıfırladım
        if oyuncu.x > YOL_SAG - oyuncu.width:  # Sağ sınırın dışına çıktıysa
            oyuncu.x = YOL_SAG - oyuncu.width  # Sağ sınıra yapıştırdım
            velocity_x = 0  # Hızı sıfırladım

        # SONSUZ YOL KAYDIRMA
        yol1_y += dusman_hizi  # Birinci yol resmini aşağı kaydırdım
        yol2_y += dusman_hizi  # İkinci yol resmini aşağı kaydırdım
        if yol1_y >= YUKSEKLIK:  # Alttan çıktıysa
            yol1_y = -YUKSEKLIK  # Tekrar yukarı taşıdım
        if yol2_y >= YUKSEKLIK:  # Alttan çıktıysa
            yol2_y = -YUKSEKLIK  # Tekrar yukarı taşıdım

        # DÜŞMAN OLUŞTURMA
        if dusman_timer >= spawn_araligi:  # Zamanı geldiyse
            dusman_timer = 0  # Zamanlayıcıyı sıfırladım

            # Sadece üstünde yeterli boşluk olan şeritlere doğdurdum.
            # Böylece araçlar aynı şeritte üst üste binmez ve üç şeridi birden kapatan
            # geçilmesi imkânsız duvarlar oluşmaz.
            uygun_seritler = []
            for i, sx in enumerate(SERIT_X):
                en_ust = min([d[0].y for d in dusmanlar if d[0].x == sx], default=YUKSEKLIK)
                if en_ust >= MIN_BOSLUK:  # O şeridin en üstteki aracı yeterince aşağıdaysa
                    uygun_seritler.append(sx)

            if uygun_seritler:  # Uygun şerit varsa düşman oluşturdum
                x = random.choice(uygun_seritler)  # Uygun şeritlerden birini seçtim

                # Araç tipini son 2 üründen farklı seçtim ki aynı araç arka arkaya çok tekrar etmesin.
                secenekler = [t for t in TIP_LISTESI if t not in son_tipler]
                tip = random.choice(secenekler)  # Yakın zamanda çıkmayan tiplerden birini seçtim
                son_tipler.append(tip)  # Seçilen tipi hafızaya ekledim
                if len(son_tipler) > 2:  # Sadece son 2 tipi hatırladım
                    son_tipler.pop(0)

                dusman = py.Rect(x, -170, 120, 170)  # Ekranın üstünde yeni bir düşman kutusu oluşturdum
                dusmanlar.append((dusman, DUSMAN_TIPLERI[tip]["resim"], tip))  # Düşmanı listeye ekledim

        # DÜŞMAN HAREKETİ
        for dusman, resim, tip in dusmanlar:  # Her düşmanı aşağı hareket ettirdim
            dusman.y += dusman_hizi

        for veri in dusmanlar[:]:  # Ekranın altına inen düşmanları listeden temizledim
            if veri[0].y > YUKSEKLIK:
                dusmanlar.remove(veri)

        # ÇARPIŞMA KONTROLÜ
        # Oyuncu hitbox'ı: görselden biraz küçük, daha adil bir çarpışma alanı
        oyuncu_hitbox = py.Rect(oyuncu.x + 37, oyuncu.y + 27, 46, 110)

        carpti = False  # Kare başında çarpışmayı sıfırladım
        for dusman, resim, tip in dusmanlar:
            sol, ust, gen, yuk = DUSMAN_TIPLERI[tip]["hitbox"]  # O tipin hitbox ölçülerini sözlükten aldım
            dusman_hitbox = py.Rect(dusman.x + sol, dusman.y + ust, gen, yuk)  # Düşman hitbox'ını oluşturdum
            if oyuncu_hitbox.colliderect(dusman_hitbox):  # Kutular çakıştıysa
                carpti = True  # Çarpışmayı işaretledim
                break  # Bir çarpışma yeter, döngüden çıktım

        # ÇİZİM
        ekran.blit(yol_resim, (0, yol1_y))  # Birinci yol resmini çizdim
        ekran.blit(yol_resim, (0, yol2_y))  # İkinci yol resmini çizdim

        for dusman, resim, tip in dusmanlar:  # Tüm düşmanları çizdim
            ekran.blit(resim, (dusman.x, dusman.y))

        ekran.blit(oyuncu_resim, (oyuncu.x, oyuncu.y))  # Oyuncuyu çizdim

        # HUD (skor / rekor) — sol üstte gölgeli yazılar
        for metin, renk, y in [("Skor: " + str(skor), (255, 255, 255), 15),
                               ("Rekor: " + str(en_yuksek), (255, 220, 0), 50)]:
            ekran.blit(font.render(metin, True, (0, 0, 0)), (17, y + 2))  # Gölge
            ekran.blit(font.render(metin, True, renk), (15, y))  # Yazı

        py.display.update()  # Kareyi ekrana yansıttım

        # ---------- OYUN BİTTİ ----------
        if carpti:  # Çarpışma olduysa
            if skor > en_yuksek:  # Rekor kırıldıysa
                en_yuksek = skor  # Rekoru güncelledim
                en_yuksek_yaz(en_yuksek)  # Dosyaya kaydettim

            game_over = True  # Oyun bitti ekranını açtım
            while game_over:
                ekran.blit(gameover_resim, (0, 0))  # Oyun bitti arka planını çizdim
                if not gameover_var:  # Resim yoksa yazılı bir ekran gösterdim
                    yazi_ciz("OYUN BITTI", buyuk_font, (255, 255, 255), 300)
                    yazi_ciz("Skor: " + str(skor), font, (255, 255, 255), 370)
                    yazi_ciz("Rekor: " + str(en_yuksek), font, (255, 220, 0), 410)
                    yazi_ciz("Tekrar icin ENTER", kucuk_font, (220, 220, 220), 480)
                    yazi_ciz("Menu icin ESC", kucuk_font, (220, 220, 220), 515)
                py.display.update()

                for event in py.event.get():  # Oyun bitti ekranındaki olayları kontrol ettim
                    if event.type == py.QUIT:  # Pencere kapatıldıysa programdan çıktım
                        game_over = False
                        oynaniyor = False
                        flag = False
                    if event.type == py.KEYDOWN:
                        if event.key == py.K_RETURN:  # ENTER ile hemen yeni oyun başlattım
                            game_over = False
                            oynaniyor = False
                        if event.key == py.K_ESCAPE:  # ESC ile ana menüye döndüm
                            game_over = False
                            oynaniyor = False
                            menu = True

py.quit()  # Pygame'i düzgünce kapatıp programı sonlandırdım