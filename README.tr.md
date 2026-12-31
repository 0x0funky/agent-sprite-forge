# Agent Sprite Forge

Diller: [English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | **Türkçe**

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge banner" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>Bir isteği 2D oyun sanatına dönüştüren ajan becerileri: karakterler, hareketler, haritalar ve doğrudan tarayıcıda oynayabileceğiniz eksiksiz oyunlar.</strong>
  <br />
  Claude Code, Codex, Grok ve Antigravity için. <a href="#tek-bir-yapay-zeka-aboneliği-yeterlidir">Tek bir yapay zeka aboneliği yeterlidir</a> ve API anahtarına ihtiyacınız yoktur.
</p>

<p align="center">
  <a href="#tek-bir-yapay-zeka-aboneliği-yeterlidir">Hangi Yapay Zeka?</a> ·
  <a href="#hızlı-başlangıç">Hızlı Başlangıç</a> ·
  <a href="#neler-üretir">Neler Üretir</a> ·
  <a href="#ne-söylemeli">İstemler</a> ·
  <a href="#bununla-yapılan-oyunlar">Oyunlar</a> ·
  <a href="#tüm-sayfalar">Tüm Sayfalar</a> ·
  <a href="./CHANGELOG.md">Değişiklik Günlüğü</a>
</p>

<p align="center">
  <img src="./src/playable/giant.webp" alt="Tilki kulaklı bir kılıç ustası taş fenerden yapılmış bir deve üç tilki ateşi gönderir; devin kolu tuttuğu sütunla birlikte kırılır, bu yüzden mavi ateş püskürtür ve kadın üzerinden atlayıp karşılık verir" width="410" />
  <img src="./src/playable/street.webp" alt="Sarı yağmurluklu bir kurye çocuk yağmurlu bir gecede liman sokağında koşar ve şemsiyesiyle kurbağalar ile bir fener hayaletine karşı savaşır" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="Hasır şapkalı ve büyük fırçalı küçük bir ressam şelalenin altındaki ahşap köprüden geçer, çayır yoluna bir iz çizer ve önünden çekilen uzun otların arasından yürür" width="410" />
  <img src="./src/playable/painter-night.webp" alt="Karanlık bir ormanda ressam fener çiçeklerinin dibine ışık çizer; çiçekler açılıp parlar ve etraflarına renkler geri döner" width="410" />
  <br />
  ▶ Videolar: <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1'deki yenilikler (75 sn)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">her yapay zekanın yapabildikleri (66 sn)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">yukarıdaki üç oyun (1:43)</a>
</p>

<p align="center">
  <strong>Kurulum olmadan mı istiyorsunuz?</strong> Tarayıcı sürümü üzerinde düşünüyoruz: bir karakteri tarif edin, tüm hareketleriyle geri alın. <a href="https://asf.suixu.ai/?from=readme-en"><strong>Kullanır mıydınız? 3 soru →</strong></a>
  <br />
  <strong>Ürününüzde ASF mi kullanıyorsunuz?</strong> Sizin için uyarlayabilir ve sürdürebiliriz. <a href="https://x.com/0x0funky"><strong>X üzerinden bizimle konuşun</strong></a> veya <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a> adresine yazın.
</p>

## Tek bir yapay zeka aboneliği yeterlidir

Codex, Grok veya Antigravity tek başına yapabilir. Claude Code çok iyi yönetir ancak çizim yapamaz; bu yüzden yanında bunlardan birine ihtiyaç duyar.

Burada dört farklı kurulum aynı bitmiş sprite'ı ve aynı isteği (uçan yan tekme) aldı. Tek dayanakları ASF'nin rehberleriydi:

<p align="center">
  <img src="./src/which-ai/fighters.webp" alt="Uzun turkuaz örgülü bir dövüşçü zıplayıp hasır bir direği ikiye böler, dört kez: Codex ile, Grok ile, Claude + Codex ile ve Claude + Codex + Grok ile yapılmış; önce oyun hızında, sonra yavaşça" width="820" />
</p>

| Elinizdeki | Kim ne yapar | Bu tekme ve koşu ne kadar sürdü |
|---|---|---|
| **Codex** | Yönetir ve çizer. | 6 görsel, 13 dakika |
| **Grok** | Yönetir ve video modeli hareket ettirir. | 3 klip, 22 dakika |
| **Claude Code + Codex** | Claude yönetir, Codex çizer. | 12 görsel, 101 dakika |
| **Claude Code + Codex + Grok**<br />bizim seçimimiz | Bir Grok klibi hareketi gösterir, Codex her çizimi boyar, Claude yönetir ve kontrol eder. | 13 görsel ve 2 klip, 65 dakika |
| **Antigravity** | Yönetir ve çizer. [Başka bir figür üzerinde](./docs/which-ai.md#the-same-robot) denedik. | 2 görsel, 23 dakika; ardından görsel kotası doldu |

Tek bir cümle de yeterlidir. Bu iki su samurunun her biri (sprite ve vuruş) tek bir yapay zeka tarafından *"Kareli gömlekli, büyük baltalı tıknaz bir su samuru oduncu, yandan görünüm aksiyon oyunu için gerçek piksel sanatı: ayakta durup nefes alma ve baltayla bir ağır vuruş."* isteminden üretildi.

<p align="center">
  <img src="./src/which-ai/otters.webp" alt="Kareli gömlekli iki su samuru oduncu baltayla bir kütüğü yarar: Codex'inki geniş ve sarı şapkalı, Grok'unki ince ve başı açık" width="820" />
  <br />
  <sub>Codex: 5 görsel, 13 dakika. Grok: 6 görsel ve bir klip, 30 dakika.</sub>
</p>

<sub>Her biri tek bir çalıştırmadır; bu nedenle her kurulumun neler yapabileceğini gösterir, bir sıralama değildir. Sahne, direkler ve kütükler, ışık, vuruş efektleri ve ağır çekim tarafımızdan eklenmiştir.</sub>

**Bizim seçimimizi elde etmek için** aynı bilgisayarda Codex ve Grok CLI'larına giriş yapın ve Claude Code içinde şunu söyleyin:

```text
Bitmiş sprite'ım hero.png üzerinde $video2dsprite ve $generate2dsprite kullan: [hazırlıktan tekrar ayağa kalkışa kadar hareket]. Hareketi bir Grok klibinden al, ardından Codex'in her çizimi sprite'ın kendi noktaları üzerinde temizce boyamasını sağla. Boyamadan önce seçtiğin kareleri bana göster.
```

[Her yapay zekanın yapabildikleri ve yapamadıkları, seçimimizin nasıl çalıştığı ve zayıf noktalarıyla tüm denemeler →](./docs/which-ai.md)

## Hızlı Başlangıç

**1. Kurulum.** Claude Code içinde eklenti olarak:

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Codex, Grok veya Antigravity içinde:

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex    # Grok: --host grok   Antigravity: --host agents
```

**2. Yeni bir oturum açın** ve ne istediğinizi söyleyin. Ajan, giriş yaptığınız Codex, Antigravity veya Grok CLI ile çizim yapar; [API anahtarları](./docs/routes-and-keys.md#setting-api-keys) isteğe bağlıdır.

**3. Yalnızca bazı şeyler için:** klipler [ffmpeg](https://ffmpeg.org/) 5.1 veya üzeri gerektirir; HD-2D savaşları ve side-scroller'lar [Blender](https://www.blender.org/download/) 4.2 veya üzeri (ücretsiz) gerektirir. [Tüm gereksinimler](./docs/tools.md#requirements)

## Neler Üretir

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="Dolunay altında bir bambu ormanındaki ahşap yürüyüş yolunda çömelmiş tilki kulaklı beyaz saçlı bir kılıç ustası zıplayıp kılıcını indirir; ardından aynı sıçrayış daha yavaş tekrarlanır" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-move-is-painted">Sözcüklerden hareketler</a></strong>
      <br />
      <sub>Ne olduğunu söyleyin; görsel modeli anahtar çizimleri ve aradakileri tasarlar. Video klibi yok, iskelet yok.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="Çizgili tenteli bir yemek arabası ve kırmızı çatılı bir kuyu taş döşeli bir meydanda dönerken etraflarında bir lamba dolaşır; ikisi de parçalara ayrılıp tekrar birleşir" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-thing-is-made">Dönen, ışık alan ve kırılan nesneler</a></strong>
      <br />
      <sub>Tek bir çizim 32 yüze ve bir parça yığınına dönüşür.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="Kırmızı başörtülü aynı genç demirci bir halka içinde sekiz kez, aynı anda sekiz yöne yürürken aralarında tek bir lamba döner" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md">Sekiz yön</a></strong>
      <br />
      <sub>Üstten görülen haritalar için ayakta duran ve yürüyen küçük figürler.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="Ressam kendisinden yana eğilen uzun otların arasından bir su samurunu kovalar; saman balyalarının, acı baklaların ve içinde uçurtma takılı bir ağacın yanından geçer" width="400" />
      <br />
      <strong><a href="./docs/playable-games.md">Yaşayan haritalar ve oynanabilir oyunlar</a></strong>
      <br />
      <sub>HD-2D savaşları, gerçek derinlikli side-scroller'lar, rüzgarlı, sulu ve lambalı haritalar. Her biri tek bir HTML dosyasıdır.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/aria-in-scene.gif" alt="Aria üretilmiş bir çayır boyunca koşar, bir kılıç hamlesi için durur ve koşmaya devam eder" width="400" />
      <br />
      <strong><a href="./docs/sprite-sets.md">Tek bir kareden eksiksiz bir set</a></strong>
      <br />
      <sub>Bir görseli onaylarsınız; bekleme, yürüme, koşma, saldırı, zıplama ve hasar alma her biri bir klip olarak gelir. HD veya piksel.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/pixel-v07/cast.gif" alt="Katanalı bir tapınak koruyucusu, gezgin bir kılıç ustası, çekiciyle Forge Bot ve hasır şapkalı bir tanuki ruhu gün batımında bir savaş alanında durur ve bekler" width="400" />
      <br />
      <strong><a href="./docs/pixel-styles.md">Yapay zeka görsellerinden gerçek pikseller</a></strong>
      <br />
      <sub>Beğendiğiniz bir görselin görünümünde, tek bir ızgara üzerinde gerçek 1x sprite'lar.</sub>
    </td>
  </tr>
</table>

Ayrıca: Tiled, Godot 4 ve LDtk için çarpışma (collision) içeren [haritalar](./docs/maps.md), simgeler, sahne nesneleri (props) ve efektler.

## Ne Söylemeli

Köşeli parantezleri kendi dünyanızla doldurun; ajan eksik olanı sorar.

```text
2D [oyun türü] için sağa bakan, yandan görünümlü [kim] karakterinin ana karesini oluşturmak için $generate2dsprite kullan. Bana üç deneme göster. Ardından onayladığımı $video2dsprite ile bekleme, koşma, saldırı ve hasar almaya dönüştür ve Godot için dışa aktar.
```

```text
Bitmiş sprite'ım hero.png üzerinde $generate2dsprite kullan ve görsel modelinin video klibi olmadan anahtar çizimlerden bir saldırı tasarlamasını sağla: [hazırlıktan tekrar ayağa kalkışa kadar ne olduğu ve her elin ne yaptığı]. Devam etmeden önce bana altı anahtar çizimi göster.
```

```text
Oyunumun üstten eğik açıyla gördüğü şekilde, style.png tarzında dönen, ışık alan ve kırılan [iki veya üç nesne] yapmak için $generate2dsprite kullan.
```

```text
Tarayıcıda içinde yürüyebileceğim, üstten görünümlü yaşayan bir harita yapmak için $generate2dmap kullan: [bir yer], [ne zaman], [iki veya üç malzemeden] yapılmış. Yalnızca orada [üç şey] bulunur.
```

```text
Tarayıcıda oynayabileceğim bir HD-2D bölüm sonu canavarı (boss) savaşı yapmak için $generate2dmap kullan: [kim] [neye] karşı, [nerede ve ne zaman]. [Hangi parçaları] kırılabilir ve ardından başka bir şekilde savaşır. Önce seçebileceğim dört tarz göster.
```

[Daha fazla istem →](./docs/prompts.md)

## Nasıl Çalışır

1. **Ne istediğinizi söylersiniz.** Ajan eksik olanı sorar; boyut, görünüm ve hareketi planlar.
2. **Bir yapay zeka çizer**, zaten sahip olduğunuz model. Üzerine bir şey inşa edilmeden önce ilk görseli onaylarsınız.
3. **Araçlar ölçer ve onarır**: arka plan, piksel ızgarası, boyut, renkler, zamanlama, kaymaması gereken ayaklar. Yalnızca hatalı çizim yeniden boyanır.
4. **Motorunuz için dosyalar alırsınız**: zamanlamalı PNG kareleri ve sprite sheet'leri, Aseprite, Godot 4, web için WebM ve MP4, haritalar için Tiled ve LDtk, oynanabilir bir sayfa için tek bir HTML dosyası.

Bilmeniz gereken üç şey: Ellere ve yüzlere kendiniz bakın; araçlar bunları değerlendiremez. Oynanabilir sayfalar motor projeleri değil web sayfalarıdır ve tek bir Windows PC'de Chrome ile Edge'de denenmiştir. Neyin kanıtlandığı ve neyin kanıtlanmadığı [bilinen sınırlamalar](./docs/known-limitations.md) sayfasında yer alır.

## Bununla Yapılan Oyunlar

En üstteki üçü bizimdir: bir HD-2D boss savaşı, yağmurlu bir liman sokağında geçen bir side-scroller ve küçük bir hikayeye sahip yaşayan bir harita ([nasıl yapıldıkları](./docs/playable-games.md)). Sizinkiler bunlara benzemeyecektir, çünkü ASF'nin [kendine ait bir görünümü yoktur](./docs/playable-games.md#your-world-not-ours).

<p align="center">
  <a href="./docs/showcase.md"><img src="./src/which-ai/earlier.webp" alt="Üç eski çalışma: parlayan lav kayaları arasında bir tilki büyücü, nehirli bir kule savunma haritası, yıkık bir kalede buz ejderhasıyla yüzleşen küçük bir grup" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">Önceki oyunlar ve çalışmalar →</a>
</p>

## Tüm Sayfalar

| Sayfa | İçeriği |
|---|---|
| [Elinizde hangi yapay zeka var?](./docs/which-ai.md) | Sayılar ve zayıf noktalarla tüm karşılaştırmalar |
| [Sözcüklerden hareketler, dönen nesneler, sekiz yön](./docs/moves-things-directions.md) | v1.1'de yeni |
| [Tek bir kahramandan oynanabilir bir oyuna](./docs/playable-games.md) | v1.0'da yeni: HD-2D savaşları, side-scroller'lar, yaşayan haritalar |
| [Piksel stilleri](./docs/pixel-styles.md) | Gerçek pikseller (v0.7), piksel görünümleri (v0.6), hibit ve efektleri (v0.5) |
| [Tek bir kare, eksiksiz bir eylem seti](./docs/sprite-sets.md) | Kliplerle yöntem (v0.4), adım adım ve motor dışa aktarımları |
| [Haritalar](./docs/maps.md) | Harita türleri, kontroller, dışa aktarımlar |
| [Rotalar, sağlayıcılar ve API anahtarları](./docs/routes-and-keys.md) | Hangi görsel ve video modellerinin hangi sırayla kullanıldığı; anahtarlar; harcama |
| [Kurulum, beceriler, araçlar, gereksinimler](./docs/tools.md) | Kutunun içindeki her şey |
| [Önerilen istemler](./docs/prompts.md) | Kopyalamak için |
| [Önceki sürümlerden oyunlar ve çalışmalar](./docs/showcase.md) | Prototipler, efekt sayfaları, kodla çizilmiş sanat |
| [Canlı testler](./docs/validation-2026-12-27.md), [öncekiler](./docs/validation-2026-10-06.md), [bilinen sınırlamalar](./docs/known-limitations.md) | Nelerin denendiği ve nelerin denenmediği |

## Lisans ve Atıflar

**Lisans:** MIT, bkz. [LICENSE](./LICENSE). Bu deponun kodunu ve dokümantasyonunu kapsar, onunla ürettiklerinizi değil: bir yapay zeka modelinden gelen görseller ve videolar o sağlayıcının koşullarına tabidir. Sahibi olmadığınız karakterleri veya kişileri kopyalamayın ya da istemle üretmeyin.

**Üçüncü taraflar:** İsteğe bağlı piksel efektleri rotası, Patch tarafından geliştirilen ve kendiniz klonladığınız ayrı bir MIT projesi olan [pixelfx](https://github.com/patch-gg/pixelfx)'i çalıştırır; buraya dahil değildir. Her render bir `CREDITS.txt` yazar: karelerle birlikte saklayın ve oyununuzda pixelfx'e atıfta bulunun. pixelfx de Hugo Duprez'in Sprite Fusion piksel sanatı VFX'ine (MIT) ve rehan-remade'in Hollow Crown'ına (MIT) atıfta bulunur. hibit görsellerimizdeki efektler [CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt) içinde belirtilmiştir. Tüm ayrıntılar: [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

## Yıldız Geçmişi

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>
