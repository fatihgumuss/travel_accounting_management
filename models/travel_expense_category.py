# -*- coding: utf-8 -*-
# Seyahat Muhasebe Yönetimi - Masraf Kategorisi Modeli

from odoo import models, fields, api


class TravelExpenseCategory(models.Model):
    """Seyahat masraf kategorisi modeli.
    
    Ulaşım, Konaklama, Yemek gibi masraf türlerini tanımlar.
    Her kategoriye varsayılan bir gider hesabı atanabilir.
    """
    _name = 'travel.expense.category'
    _description = 'Seyahat Masraf Kategorisi'
    _order = 'sequence, name'

    name = fields.Char(
        string='Kategori Adı',
        required=True,
        translate=True,
    )
    code = fields.Char(
        string='Kısa Kod',
        required=True,
    )
    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Varsayılan Gider Hesabı',
        help='Bu kategori seçildiğinde masraf kalemine otomatik atanacak gider hesabı.',
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Masraf Ürünü',
        domain="[('can_be_expensed', '=', True)]",
        help='Odoo Masraflar modülünde kullanılacak masraf ürünü eşleştirmesi.',
    )
    active = fields.Boolean(
        string='Aktif',
        default=True,
    )
    sequence = fields.Integer(
        string='Sıra',
        default=10,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Şirket',
        default=lambda self: self.env.company,
    )
