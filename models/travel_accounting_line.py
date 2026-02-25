# -*- coding: utf-8 -*-
# Seyahat Muhasebe Yönetimi - Fiş/Masraf Kalemi Modeli

from odoo import models, fields, api


class TravelAccountingLine(models.Model):
    """Seyahat muhasebe kaydına ait fiş/masraf kalemi modeli.
    
    Her satır bir fiş veya harcama kalemini temsil eder.
    KDV hesaplaması Odoo'nun account.tax.compute_all() metodu ile yapılır.
    """
    _name = 'travel.accounting.line'
    _description = 'Seyahat Muhasebe Fiş Kalemi'
    _order = 'expense_date, id'

    # --- İlişkisel Alanlar ---
    travel_id = fields.Many2one(
        comodel_name='travel.accounting.record',
        string='Seyahat Kaydı',
        required=True,
        ondelete='cascade',
        index=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Şirket',
        related='travel_id.company_id',
        store=True,
        readonly=True,
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Para Birimi',
        related='travel_id.currency_id',
        store=True,
        readonly=True,
    )

    # --- Temel Alanlar ---
    name = fields.Char(
        string='Açıklama',
        required=True,
        help='Fiş konusu veya harcama açıklaması.',
    )
    expense_date = fields.Date(
        string='Harcama Tarihi',
        required=True,
        default=fields.Date.context_today,
    )
    category_id = fields.Many2one(
        comodel_name='travel.expense.category',
        string='Masraf Kategorisi',
        help='Ulaşım, Konaklama, Yemek vb.',
    )
    expense_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Gider Hesabı',
        help='Muhasebe fişinde borçlandırılacak gider hesabı.',
    )

    # --- Miktar ve Fiyat ---
    quantity = fields.Float(
        string='Miktar',
        default=1.0,
        required=True,
    )
    unit_price = fields.Float(
        string='Birim Fiyat',
        required=True,
        digits='Product Price',
        help='KDV hariç birim fiyat.',
    )

    # --- Vergi ---
    tax_ids = fields.Many2many(
        comodel_name='account.tax',
        relation='travel_accounting_line_tax_rel',
        column1='line_id',
        column2='tax_id',
        string='KDV Oranları',
        help='Uygulanacak vergi oranları.',
    )
    tax_amount = fields.Monetary(
        string='KDV Tutarı',
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
    )
    total_amount = fields.Monetary(
        string='Toplam Tutar',
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
        help='KDV dahil toplam tutar.',
    )

    # --- Fiş Bilgileri ---
    receipt_number = fields.Char(
        string='Fiş/Fatura No',
    )
    receipt_date = fields.Date(
        string='Fiş Tarihi',
        help='Fatura veya fiş üzerindeki tarih.',
    )
    vendor_name = fields.Char(
        string='Tedarikçi Adı',
        help='Satıcı/tedarikçi adı (serbest metin).',
    )
    vendor_id = fields.Many2one(
        comodel_name='res.partner',
        string='Tedarikçi',
        help='Odoo partner kaydından seçim (opsiyonel).',
    )
    payment_method = fields.Selection(
        selection=[
            ('cash', 'Nakit'),
            ('credit_card', 'Kredi Kartı'),
            ('bank_transfer', 'Banka Transferi'),
            ('company_card', 'Şirket Kartı'),
        ],
        string='Ödeme Yöntemi',
        default='cash',
    )

    # --- Ekler ---
    attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        relation='travel_accounting_line_attachment_rel',
        column1='line_id',
        column2='attachment_id',
        string='Fiş Görseli/PDF',
    )

    # --- Notlar ---
    note = fields.Char(
        string='Satır Notu',
    )

    # --- Analitik ---
    analytic_account_id = fields.Many2one(
        comodel_name='account.analytic.account',
        string='Analitik Hesap',
        help='Proje veya departman bazlı maliyet takibi.',
    )

    # --- Masraf Entegrasyonu ---
    expense_id = fields.Many2one(
        comodel_name='hr.expense',
        string='Masraf Kaydı',
        readonly=True,
        copy=False,
        help='Odoo Masraflar modülünde oluşturulan ilişkili masraf kaydı.',
    )

    # --- Hesaplamalar ---
    @api.depends('quantity', 'unit_price', 'tax_ids')
    def _compute_amounts(self):
        """KDV tutarı ve toplam tutarı hesapla.
        
        Odoo'nun account.tax.compute_all() metodu kullanılarak
        gerçek vergi hesaplaması yapılır.
        """
        for line in self:
            # Net tutar (KDV hariç)
            price_subtotal = line.unit_price * line.quantity
            tax_amount = 0.0
            total_amount = price_subtotal

            if line.tax_ids:
                # Odoo vergi hesaplama motoru
                taxes = line.tax_ids.compute_all(
                    price_unit=line.unit_price,
                    currency=line.currency_id or line.company_id.currency_id,
                    quantity=line.quantity,
                    product=False,
                    partner=False,
                )
                tax_amount = taxes['total_included'] - taxes['total_excluded']
                total_amount = taxes['total_included']
            
            line.tax_amount = tax_amount
            line.total_amount = total_amount

    # --- Onchange ---
    @api.onchange('category_id')
    def _onchange_category_id(self):
        """Kategori seçildiğinde varsayılan gider hesabını ata."""
        if self.category_id and self.category_id.account_id:
            self.expense_account_id = self.category_id.account_id
        elif self.travel_id and self.travel_id.expense_account_id:
            self.expense_account_id = self.travel_id.expense_account_id

    @api.onchange('travel_id')
    def _onchange_travel_id(self):
        """Seyahat kaydı değiştiğinde varsayılan gider hesabını ata."""
        if self.travel_id and self.travel_id.expense_account_id and not self.expense_account_id:
            self.expense_account_id = self.travel_id.expense_account_id
