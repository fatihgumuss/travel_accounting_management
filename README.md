# Travel Accounting Management — Odoo 18 CE

Şirket çalışanlarının seyahat harcamalarını muhasebe birimi aracılığıyla kaydeden, onaylayan ve otomatik **tedarikçi faturası** ile **masraf raporu** oluşturan Odoo 18 Community Edition modülü.

---

## Özellikler

| Özellik | Açıklama |
|---|---|
| **Seyahat Kaydı** | Çalışan, tarih, destinasyon ve amaç bilgilerini içeren ana kayıt |
| **Fiş / Masraf Kalemleri** | Her fişe ait harcama satırları; miktar, birim fiyat, KDV ve analitik hesap desteği |
| **Masraf Kategorileri** | Ulaşım, Konaklama, Yemek vb. önceden tanımlı kategoriler & varsayılan gider hesabı |
| **4 Aşamalı İş Akışı** | Taslak → Onay Bekliyor → Onaylandı → Muhasebeye İşlendi |
| **Otomatik Tedarikçi Faturası** | Onay sonrası `account.move (in_invoice)` oluşturulur; Faturalama modülünde görünür |
| **Ödeme Kaydetme** | Standart Odoo ödeme sihirbazı ile fatura üzerinden ödeme & otomatik mutabakat |
| **Otomatik Masraf Raporu** | Kategori–ürün eşleştirmesi yapıldıysa `hr.expense.sheet` otomatik oluşturulur |
| **QWeb PDF Raporu** | Seyahat muhasebe kaydını detaylı PDF olarak yazdırma |
| **Pivot & Grafik Analiz** | Departman, çalışan ve kategori bazlı harcama analizleri |
| **Rol Tabanlı Erişim** | Muhasebe Kullanıcısı ve Muhasebe Müdürü güvenlik grupları |
| **Kayıt Kuralları** | Kullanıcılar yalnızca kendi kayıtlarını, müdürler tüm kayıtları görür |
| **Çoklu Dil** | Türkçe (`tr.po`) çeviri desteği |

---

## Gereksinimler

- **Odoo 18.0 Community Edition**
- Bağımlı modüller: `account`, `hr`, `hr_expense`, `mail`, `base_setup`

---

## Kurulum

```bash
# 1. Modülü Odoo addons dizinine kopyalayın
cp -r travel_accounting_management /path/to/odoo/addons/

# 2. Odoo'yu yeniden başlatın
sudo systemctl restart odoo

# 3. Uygulamalar menüsünden modülü yükleyin
#    Uygulamalar → "Travel Accounting" arayın → Yükle
```

Veya komut satırından:

```bash
./odoo-bin -u travel_accounting_management -d your_database
```

---

## Modül Yapısı

```
travel_accounting_management/
├── __init__.py
├── __manifest__.py
├── README.md
├── data/
│   ├── expense_category_data.xml      # Varsayılan masraf kategorileri
│   └── ir_sequence_data.xml           # Otomatik kayıt numarası (MUH-SEY/YYYY/XXXX)
├── i18n/
│   └── tr.po                          # Türkçe çeviri dosyası
├── models/
│   ├── __init__.py
│   ├── travel_accounting_record.py    # Ana seyahat kaydı modeli
│   ├── travel_accounting_line.py      # Fiş / masraf kalemi modeli
│   └── travel_expense_category.py     # Masraf kategorisi modeli
├── report/
│   ├── travel_accounting_report.xml         # QWeb rapor şablonu
│   └── travel_accounting_report_action.xml  # Rapor aksiyonu
├── security/
│   ├── res_groups.xml                 # Güvenlik grupları
│   ├── ir.model.access.csv           # Erişim hakları
│   └── record_rules.xml              # Kayıt kuralları
└── views/
    ├── menu_views.xml                 # Menü tanımları
    ├── travel_accounting_record_views.xml  # Ana kayıt görünümleri (form/list/kanban/pivot/graph)
    ├── travel_accounting_line_views.xml    # Fiş kalemi görünümleri
    └── travel_expense_category_views.xml  # Kategori görünümleri
```

---

## Kullanım

### 1. Masraf Kategorilerini Yapılandırın
**Seyahat Muhasebe → Yapılandırma → Masraf Kategorileri**

Her kategoriye:
- Varsayılan **gider hesabı** atayın
- Masraflar modülü entegrasyonu için **masraf ürünü** eşleştirin

### 2. Yeni Seyahat Kaydı Oluşturun
**Seyahat Muhasebe → Kayıtlarım → Oluştur**

- Çalışan, seyahat tarihleri ve destinasyonu girin
- **Muhasebe Defteri**: Satın alma defteri seçili gelir
- **Borç Hesabı**: `liability_payable` tipinde bir hesap seçin

### 3. Fiş Kalemlerini Ekleyin
- Harcama tarihi, açıklama, kategori, miktar, birim fiyat
- KDV oranlarını seçin (otomatik hesaplama)
- İsterseniz fiş görseli/PDF ekleyin

### 4. İş Akışını Takip Edin

| Adım | Buton | Sonuç |
|---|---|---|
| Taslak → Onay | **Onaya Gönder** | Gider hesabı kontrolü yapılır |
| Onay → Onaylandı | **Onayla** _(Müdür)_ | Yönetici onayı |
| Onaylandı → İşlendi | **Muhasebe Fişi Oluştur** _(Müdür)_ | Tedarikçi faturası + masraf raporu oluşur |
| İşlendi → Ödeme | **Ödeme Kaydet** | Standart Odoo ödeme sihirbazı açılır |

### 5. Raporlar & Analiz
- **Seyahat Harcama Raporları**: Departman / çalışan bazlı pivot & grafik
- **Kategori Bazlı Harcamalar**: Pasta grafik ile harcama dağılımı
- **PDF Rapor**: Seyahat kaydını detaylı yazdırma

---

## Güvenlik Grupları

| Grup | Yetkiler |
|---|---|
| **Muhasebe Kullanıcısı** | Kayıt oluşturma, düzenleme, onaya gönderme. Sadece kendi kayıtlarını görür. |
| **Muhasebe Müdürü** | Tüm kayıtları görme, onaylama, muhasebe fişi oluşturma, ödeme kaydetme, silme. |

---

## Teknik Detaylar

### Modeller

| Model | Açıklama |
|---|---|
| `travel.accounting.record` | Ana seyahat muhasebe kaydı |
| `travel.accounting.line` | Harcama / fiş kalemi satırı |
| `travel.expense.category` | Masraf kategorisi tanımı |

### Entegrasyonlar

- **Faturalama (`account`)**: Tedarikçi faturası olarak oluşur → Faturalama > Tedarikçi Faturaları'nda görünür
- **Masraflar (`hr_expense`)**: Otomatik `hr.expense.sheet` oluşturulur → Masraflar modülünde görünür
- **Chatter (`mail`)**: Kayıt geçmişi, mesajlaşma ve aktivite takibi

---

## Lisans

Bu modül [LGPL-3](https://www.gnu.org/licenses/lgpl-3.0.html) lisansı altında dağıtılmaktadır.
