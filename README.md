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

---

## Gereksinimler

- **Odoo 18.0 Community Edition**
- Bağımlı modüller: `account`, `hr`, `hr_expense`, `mail`, `base_setup`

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
- **Chatter (`mail`)**: Kayıt geçmişi, mesajlaşma ve aktivite takibi

---

## Lisans

Bu modül [LGPL-3](https://www.gnu.org/licenses/lgpl-3.0.html) lisansı altında dağıtılmaktadır.
