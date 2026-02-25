# -*- coding: utf-8 -*-
# Seyahat Muhasebe Yönetimi - Ana Seyahat Muhasebe Kaydı Modeli

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class TravelAccountingRecord(models.Model):
    """Seyahat Muhasebe Kaydı ana modeli.
    
    Muhasebeci tarafından çalışan adına açılan seyahat harcama kayıtlarını
    yönetir. Dört aşamalı iş akışı sunar:
    1. Kayıt oluşturma (draft)
    2. Onaya gönderme (submitted)
    3. Onaylama (approved)
    4. Muhasebe fişi oluşturma (posted)
    """
    _name = 'travel.accounting.record'
    _description = 'Seyahat Muhasebe Kaydı'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'
    _rec_name = 'name'

    # --- Temel Alanlar ---
    name = fields.Char(
        string='Kayıt No',
        required=True,
        readonly=True,
        default='Yeni',
        copy=False,
        tracking=True,
    )
    trip_name = fields.Char(
        string='Seyahat Adı/Konusu',
        required=True,
        tracking=True,
    )
    reference = fields.Char(
        string='Harici Referans',
        help='Harici referans veya evrak numarası.',
        copy=False,
    )

    # --- Çalışan ve Departman ---
    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Çalışan',
        required=True,
        tracking=True,
        help='Seyahati gerçekleştiren çalışan.',
    )
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Departman',
        tracking=True,
        help='Çalışanın bağlı olduğu departman.',
    )

    # --- Şirket ve Kullanıcı ---
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Şirket',
        required=True,
        default=lambda self: self.env.company,
    )
    accounting_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Muhasebeci',
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
        help='Kaydı giren muhasebeci.',
    )

    # --- Tarihler ---
    travel_start_date = fields.Date(
        string='Seyahat Başlangıç',
        required=True,
        tracking=True,
    )
    travel_end_date = fields.Date(
        string='Seyahat Bitiş',
        required=True,
        tracking=True,
    )
    accounting_date = fields.Date(
        string='Muhasebe Fiş Tarihi',
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )

    # --- Yer ve Amaç ---
    destination = fields.Char(
        string='Gidilen Yer/Şehir',
        tracking=True,
    )
    purpose = fields.Text(
        string='Seyahat Amacı',
    )

    # --- Muhasebe Alanları ---
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Para Birimi',
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Muhasebe Defteri',
        required=True,
        domain="[('type', '=', 'purchase'), ('company_id', '=', company_id)]",
        default=lambda self: self._default_journal(),
        help='Tedarikçi faturasının oluşturulacağı satın alma defteri.',
    )
    expense_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Varsayılan Gider Hesabı',
        help='Masraf kalemlerine otomatik atanacak gider hesabı.',
    )
    payable_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Borç Hesabı',
        domain="[('account_type', '=', 'liability_payable'), ('company_id', '=', company_id)]",
        help='Çalışana olan borç hesabı. Boş bırakılırsa çalışan ortağının varsayılan borç hesabı kullanılır.',
    )

    # --- Fiş Kalemleri ---
    receipt_line_ids = fields.One2many(
        comodel_name='travel.accounting.line',
        inverse_name='travel_id',
        string='Fiş Kalemleri',
        copy=True,
    )

    # --- Durum ---
    state = fields.Selection(
        selection=[
            ('draft', 'Taslak'),
            ('submitted', 'Onay Bekliyor'),
            ('approved', 'Onaylandı'),
            ('posted', 'Muhasebeye İşlendi'),
            ('cancelled', 'İptal Edildi'),
        ],
        string='Durum',
        default='draft',
        required=True,
        tracking=True,
        copy=False,
    )

    # --- Hesaplanan Alanlar ---
    total_amount = fields.Monetary(
        string='Genel Toplam',
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
        help='KDV dahil toplam tutar.',
    )
    total_tax_amount = fields.Monetary(
        string='Toplam KDV',
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
    )
    total_net_amount = fields.Monetary(
        string='Net Tutar',
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
        help='KDV hariç toplam tutar.',
    )

    # --- Muhasebe Fişi ---
    move_id = fields.Many2one(
        comodel_name='account.move',
        string='Muhasebe Fişi',
        readonly=True,
        copy=False,
    )
    payment_state = fields.Selection(
        selection=[
            ('not_paid', 'Ödenmedi'),
            ('partial', 'Kısmi Ödendi'),
            ('paid', 'Ödendi'),
        ],
        string='Ödeme Durumu',
        compute='_compute_payment_state',
        store=False,
        copy=False,
    )

    # --- Notlar ---
    notes = fields.Html(
        string='Genel Notlar',
    )

    # --- Sayaç alanları (smart button) ---
    move_count = fields.Integer(
        string='Fiş Sayısı',
        compute='_compute_move_count',
    )
    payment_count = fields.Integer(
        string='Ödeme Sayısı',
        compute='_compute_payment_count',
    )

    # --- Masraf Entegrasyonu ---
    expense_sheet_id = fields.Many2one(
        comodel_name='hr.expense.sheet',
        string='Masraf Raporu',
        readonly=True,
        copy=False,
        help='Odoo Masraflar modülünde oluşturulan ilişkili masraf raporu.',
    )
    expense_sheet_count = fields.Integer(
        string='Masraf Raporu Sayısı',
        compute='_compute_expense_sheet_count',
    )

    # =============================================
    # Varsayılan Değerler
    # =============================================
    def _default_journal(self):
        """Şirketin varsayılan satın alma defterini getir."""
        return self.env['account.journal'].search(
            [('type', '=', 'purchase'), ('company_id', '=', self.env.company.id)],
            limit=1,
        )

    # =============================================
    # CRUD Override
    # =============================================
    @api.model_create_multi
    def create(self, vals_list):
        """Kayıt oluşturulurken otomatik sıra numarası ata."""
        for vals in vals_list:
            if vals.get('name', 'Yeni') == 'Yeni':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'travel.accounting.record'
                ) or 'Yeni'
        return super().create(vals_list)

    def write(self, vals):
        """Posted durumundaki kayıtların düzenlenmesini engelle."""
        for record in self:
            if record.state == 'posted':
                # İzin verilen alanlar: sadece state değişikliği ve notes
                allowed_fields = {'state', 'notes', 'message_main_attachment_id',
                                  'message_follower_ids', 'activity_ids',
                                  'expense_sheet_id'}
                changing_fields = set(vals.keys())
                if not changing_fields.issubset(allowed_fields):
                    raise UserError(_(
                        'Muhasebeye işlenmiş kayıtlar düzenlenemez. '
                        'Önce muhasebe fişini iptal edin.'
                    ))
        return super().write(vals)

    def unlink(self):
        """Posted durumundaki kayıtların silinmesini engelle."""
        for record in self:
            if record.state == 'posted':
                raise UserError(_(
                    'Muhasebeye işlenmiş kayıtlar silinemez. '
                    'Önce muhasebe fişini iptal edin.'
                ))
        return super().unlink()

    # =============================================
    # Hesaplama Metotları
    # =============================================
    @api.depends('receipt_line_ids.total_amount', 'receipt_line_ids.tax_amount',
                 'receipt_line_ids.unit_price', 'receipt_line_ids.quantity')
    def _compute_totals(self):
        """Fiş kalemlerinden toplam tutarları hesapla."""
        for record in self:
            lines = record.receipt_line_ids
            record.total_amount = sum(lines.mapped('total_amount'))
            record.total_tax_amount = sum(lines.mapped('tax_amount'))
            record.total_net_amount = record.total_amount - record.total_tax_amount

    def _compute_payment_state(self):
        """Tedarikçi faturasının ödeme durumunu hesapla.
        
        Odoo'nun standart vendor bill payment_state alanını kullanır.
        """
        for record in self:
            if record.move_id:
                ps = record.move_id.payment_state
                if ps in ('paid', 'in_payment'):
                    record.payment_state = 'paid'
                elif ps == 'partial':
                    record.payment_state = 'partial'
                else:
                    record.payment_state = 'not_paid'
            else:
                record.payment_state = 'not_paid'

    def _compute_move_count(self):
        """Muhasebe fişi sayacı."""
        for record in self:
            record.move_count = 1 if record.move_id else 0

    def _compute_expense_sheet_count(self):
        """Masraf raporu sayacı."""
        for record in self:
            record.expense_sheet_count = 1 if record.expense_sheet_id else 0

    def _compute_payment_count(self):
        """İlişkili ödeme sayacı."""
        for record in self:
            if record.move_id:
                payable_lines = record.move_id.line_ids.filtered(
                    lambda l: l.account_id.account_type == 'liability_payable'
                )
                # Mutabakat edilmiş ödeme kayıtlarını say
                payment_move_ids = set()
                for line in payable_lines:
                    for partial in line.matched_debit_ids:
                        if partial.debit_move_id.move_id != record.move_id:
                            payment_move_ids.add(partial.debit_move_id.move_id.id)
                    for partial in line.matched_credit_ids:
                        if partial.credit_move_id.move_id != record.move_id:
                            payment_move_ids.add(partial.credit_move_id.move_id.id)
                record.payment_count = len(payment_move_ids)
            else:
                record.payment_count = 0

    # =============================================
    # Onchange Metotları
    # =============================================
    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Çalışan seçildiğinde departmanı otomatik doldur."""
        if self.employee_id:
            self.department_id = self.employee_id.department_id

    @api.onchange('company_id')
    def _onchange_company_id(self):
        """Şirket değiştiğinde para birimi ve defteri güncelle."""
        if self.company_id:
            self.currency_id = self.company_id.currency_id
            self.journal_id = self.env['account.journal'].search(
                [('type', '=', 'purchase'), ('company_id', '=', self.company_id.id)],
                limit=1,
            )

    # =============================================
    # Kısıtlar (Constraints)
    # =============================================
    @api.constrains('travel_start_date', 'travel_end_date')
    def _check_travel_dates(self):
        """Seyahat bitiş tarihi başlangıç tarihinden önce olamaz."""
        for record in self:
            if record.travel_start_date and record.travel_end_date:
                if record.travel_end_date < record.travel_start_date:
                    raise ValidationError(_(
                        'Seyahat bitiş tarihi, başlangıç tarihinden önce olamaz.'
                    ))

    # =============================================
    # İş Akışı Butonları
    # =============================================
    def action_submit(self):
        """Taslak → Onay Bekliyor geçişi.
        
        En az bir fiş kalemi olmalı.
        """
        for record in self:
            if not record.receipt_line_ids:
                raise UserError(_(
                    'Onaya göndermek için en az bir fiş kalemi eklemelisiniz.'
                ))
            # Fiş kalemlerinde gider hesabı kontrolü
            for line in record.receipt_line_ids:
                if not line.expense_account_id:
                    raise UserError(_(
                        '"%s" fiş kaleminde gider hesabı belirtilmemiş. '
                        'Lütfen tüm kalemlere gider hesabı atayın.'
                    ) % line.name)
            record.state = 'submitted'
            record.message_post(body=_('Kayıt onaya gönderildi.'))

    def action_approve(self):
        """Onay Bekliyor → Onaylandı geçişi."""
        for record in self:
            if record.state != 'submitted':
                raise UserError(_('Sadece onay bekleyen kayıtlar onaylanabilir.'))
            record.state = 'approved'
            record.message_post(body=_('Kayıt onaylandı.'))

    def action_post(self):
        """Onaylandı → Muhasebeye İşlendi geçişi.
        
        Tedarikçi faturası (in_invoice) oluşturur. Fatura satırları
        fiş kalemlerinden, borç satırı Odoo tarafından otomatik oluşturulur.
        Masraf kategorileri uygunsa hr.expense.sheet de otomatik oluşturulur.
        """
        for record in self:
            if record.state != 'approved':
                raise UserError(_(
                    'Sadece onaylanmış kayıtlar için muhasebe fişi oluşturulabilir.'
                ))
            if not record.receipt_line_ids:
                raise UserError(_('Muhasebe fişi oluşturmak için fiş kalemi gereklidir.'))

            # Çalışanın partner kaydını bul
            partner = record.employee_id.work_contact_id or (
                record.employee_id.user_id and record.employee_id.user_id.partner_id
            )
            if not partner:
                raise UserError(_(
                    'Çalışanın iletişim ortağı (partner) kaydı bulunamadı. '
                    'Lütfen çalışan ayarlarını kontrol edin.'
                ))

            # Fatura satırlarını hazırla
            invoice_lines = record._prepare_invoice_lines()

            # Tedarikçi faturası (vendor bill) oluştur
            move_vals = {
                'move_type': 'in_invoice',
                'partner_id': partner.id,
                'journal_id': record.journal_id.id,
                'invoice_date': record.accounting_date,
                'date': record.accounting_date,
                'ref': '%s - %s' % (record.name, record.trip_name),
                'invoice_line_ids': invoice_lines,
                'company_id': record.company_id.id,
                'currency_id': record.currency_id.id,
            }
            move = self.env['account.move'].create(move_vals)

            # Borç hesabı override (kullanıcı özel bir hesap seçtiyse)
            if record.payable_account_id:
                payable_line = move.line_ids.filtered(
                    lambda l: l.account_id.account_type == 'liability_payable'
                )
                if payable_line:
                    payable_line.write({'account_id': record.payable_account_id.id})

            # Faturayı onayla
            move.action_post()

            # Kaydı güncelle
            record.move_id = move.id
            record.state = 'posted'
            record.message_post(
                body=_('Tedarikçi faturası oluşturuldu: %s') % move.name,
            )

            # Masraf raporu otomatik oluştur (mümkünse)
            record._auto_create_expense_sheet()

    def _prepare_invoice_lines(self):
        """Tedarikçi faturası satırlarını hazırla.
        
        Her fiş kalemi için bir fatura satırı oluşturulur.
        KDV ve borç hesabı satırları Odoo tarafından otomatik yönetilir.
        
        Returns:
            list: (0, 0, vals) formatında fatura satırları
        """
        self.ensure_one()
        invoice_lines = []

        for line in self.receipt_line_ids:
            line_vals = {
                'name': line.name,
                'account_id': line.expense_account_id.id,
                'quantity': line.quantity,
                'price_unit': line.unit_price,
                'tax_ids': [(6, 0, line.tax_ids.ids)],
            }
            # Analitik hesap desteği
            if line.analytic_account_id:
                line_vals['analytic_distribution'] = {
                    str(line.analytic_account_id.id): 100.0,
                }
            invoice_lines.append((0, 0, line_vals))

        return invoice_lines

    def _auto_create_expense_sheet(self):
        """Post sonrası otomatik masraf raporu oluşturmaya çalışır.
        
        Tüm fiş kalemlerinin kategorisinde product_id tanımlıysa
        masraf raporu otomatik oluşturulur. Kategori/ürün eksikse
        sessizce atlanır (kullanıcı manuel oluşturabilir).
        """
        self.ensure_one()
        if self.expense_sheet_id:
            return

        # Tüm kalemlerde product_id kontrolü
        for line in self.receipt_line_ids:
            if not line.category_id or not line.category_id.product_id:
                return  # Eksik kategori/ürün varsa sessizce atla

        try:
            # hr.expense kayıtları oluştur
            expense_vals_list = []
            for line in self.receipt_line_ids:
                payment_mode = 'own_account'
                if line.payment_method == 'company_card':
                    payment_mode = 'company_account'

                vals = {
                    'name': line.name,
                    'employee_id': self.employee_id.id,
                    'product_id': line.category_id.product_id.id,
                    'quantity': line.quantity,
                    'unit_amount': line.unit_price,
                    'total_amount_currency': line.total_amount,
                    'date': line.expense_date or self.accounting_date,
                    'payment_mode': payment_mode,
                    'company_id': self.company_id.id,
                    'currency_id': self.currency_id.id,
                    'reference': self.name,
                }
                if line.analytic_account_id:
                    vals['analytic_distribution'] = {
                        str(line.analytic_account_id.id): 100.0,
                    }
                expense_vals_list.append(vals)

            expenses = self.env['hr.expense'].create(expense_vals_list)

            # Oluşturulan expense'leri line'lara bağla
            for line, expense in zip(self.receipt_line_ids, expenses):
                line.expense_id = expense.id

            # hr.expense.sheet oluştur
            sheet = self.env['hr.expense.sheet'].create({
                'name': '%s - %s' % (self.name, self.trip_name),
                'employee_id': self.employee_id.id,
                'company_id': self.company_id.id,
                'expense_line_ids': [(6, 0, expenses.ids)],
            })

            self.expense_sheet_id = sheet.id
            self.message_post(
                body=_('Masraf raporu otomatik oluşturuldu: %s') % sheet.name,
            )
        except Exception:
            pass  # Masraf raporu oluşturulamazsa ana akışı engelleme

    def action_cancel(self):
        """Draft/Submitted → İptal geçişi."""
        for record in self:
            if record.state == 'posted':
                raise UserError(_(
                    'Muhasebeye işlenmiş kayıtlar doğrudan iptal edilemez. '
                    'Önce muhasebe fişini iptal edin.'
                ))
            if record.state not in ('draft', 'submitted'):
                raise UserError(_(
                    'Sadece taslak veya onay bekleyen kayıtlar iptal edilebilir.'
                ))
            record.state = 'cancelled'
            record.message_post(body=_('Kayıt iptal edildi.'))

    def action_reset_to_draft(self):
        """İptal → Taslak geçişi."""
        for record in self:
            if record.state != 'cancelled':
                raise UserError(_('Sadece iptal edilmiş kayıtlar sıfırlanabilir.'))
            record.state = 'draft'
            record.message_post(body=_('Kayıt taslak durumuna sıfırlandı.'))

    # =============================================
    # Smart Button Actions
    # =============================================
    def action_view_move(self):
        """Muhasebe fişini görüntüle."""
        self.ensure_one()
        if not self.move_id:
            raise UserError(_('Bu kayıt için muhasebe fişi bulunmamaktadır.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Muhasebe Fişi'),
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_create_expense_sheet(self):
        """Seyahat kaydından masraf raporu oluştur.

        Her fiş kalemi için hr.expense kaydı oluşturur ve bunları
        tek bir hr.expense.sheet altında gruplar. Kategori üzerinde
        tanımlı product_id alanını kullanarak hr.expense'in zorunlu
        product_id alanını doldurur.
        """
        self.ensure_one()
        if self.expense_sheet_id:
            raise UserError(_('Bu kayıt için zaten bir masraf raporu oluşturulmuş.'))
        if self.state != 'posted':
            raise UserError(_('Masraf raporu sadece muhasebeye işlenmiş kayıtlar için oluşturulabilir.'))
        if not self.receipt_line_ids:
            raise UserError(_('Masraf raporu oluşturmak için fiş kalemi gereklidir.'))

        # Tüm kalemlerde product_id kontrolü
        for line in self.receipt_line_ids:
            if not line.category_id or not line.category_id.product_id:
                raise UserError(_(
                    '"%s" kalemi için kategori veya kategoride masraf ürünü tanımlı değil. '
                    'Lütfen masraf kategorilerinde ürün eşleştirmesini yapın.'
                ) % line.name)

        # hr.expense kayıtları oluştur
        expense_vals_list = []
        for line in self.receipt_line_ids:
            # Ödeme modu eşleştirmesi
            payment_mode = 'own_account'
            if line.payment_method == 'company_card':
                payment_mode = 'company_account'

            vals = {
                'name': line.name,
                'employee_id': self.employee_id.id,
                'product_id': line.category_id.product_id.id,
                'quantity': line.quantity,
                'unit_amount': line.unit_price,
                'total_amount_currency': line.total_amount,
                'date': line.expense_date or self.accounting_date,
                'payment_mode': payment_mode,
                'company_id': self.company_id.id,
                'currency_id': self.currency_id.id,
                'reference': self.name,
            }
            # Analitik hesap
            if line.analytic_account_id:
                vals['analytic_distribution'] = {
                    str(line.analytic_account_id.id): 100.0,
                }
            expense_vals_list.append(vals)

        expenses = self.env['hr.expense'].create(expense_vals_list)

        # Oluşturulan expense'leri line'lara bağla
        for line, expense in zip(self.receipt_line_ids, expenses):
            line.expense_id = expense.id

        # hr.expense.sheet oluştur
        sheet_vals = {
            'name': '%s - %s' % (self.name, self.trip_name),
            'employee_id': self.employee_id.id,
            'company_id': self.company_id.id,
            'expense_line_ids': [(6, 0, expenses.ids)],
        }
        sheet = self.env['hr.expense.sheet'].create(sheet_vals)

        self.expense_sheet_id = sheet.id
        self.message_post(
            body=_('Masraf raporu oluşturuldu: %s') % sheet.name,
        )

        return {
            'type': 'ir.actions.act_window',
            'name': _('Masraf Raporu'),
            'res_model': 'hr.expense.sheet',
            'res_id': sheet.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_expense_sheet(self):
        """Masraf raporunu görüntüle."""
        self.ensure_one()
        if not self.expense_sheet_id:
            raise UserError(_('Bu kayıt için masraf raporu bulunmamaktadır.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Masraf Raporu'),
            'res_model': 'hr.expense.sheet',
            'res_id': self.expense_sheet_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_register_payment(self):
        """Ödeme kaydetme sihirbazını aç.
        
        Odoo'nun standart account.payment.register sihirbazını
        tedarikçi faturası üzerinden açar. Bu sihirbaz ödemeyi
        oluşturur ve otomatik mutabakat yapar.
        """
        self.ensure_one()
        if not self.move_id:
            raise UserError(_('Önce muhasebe fişi oluşturulmalıdır.'))
        if self.payment_state == 'paid':
            raise UserError(_('Bu kayıt zaten tamamen ödenmiştir.'))

        return {
            'name': _('Ödeme Kaydet'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment.register',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_model': 'account.move',
                'active_ids': [self.move_id.id],
            },
        }

    def action_view_payments(self):
        """İlişkili ödemeleri görüntüle."""
        self.ensure_one()
        if not self.move_id:
            raise UserError(_('Bu kayıt için muhasebe fişi bulunmamaktadır.'))

        # Mutabakat edilmiş ödeme kayıtlarını bul
        payable_lines = self.move_id.line_ids.filtered(
            lambda l: l.account_id.account_type == 'liability_payable'
        )
        payment_move_ids = set()
        for line in payable_lines:
            for partial in line.matched_debit_ids:
                if partial.debit_move_id.move_id != self.move_id:
                    payment_move_ids.add(partial.debit_move_id.move_id.id)
            for partial in line.matched_credit_ids:
                if partial.credit_move_id.move_id != self.move_id:
                    payment_move_ids.add(partial.credit_move_id.move_id.id)

        if len(payment_move_ids) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': _('Ödeme'),
                'res_model': 'account.move',
                'res_id': list(payment_move_ids)[0],
                'view_mode': 'form',
                'target': 'current',
            }
        return {
            'type': 'ir.actions.act_window',
            'name': _('Ödemeler'),
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', list(payment_move_ids))],
            'target': 'current',
        }
