# -*- coding: utf-8 -*-
{
    'name': 'Travel Accounting Management',
    'version': '18.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Seyahat harcamalarının muhasebeleştirilmesi',
    'description': """
        Şirket çalışanlarının seyahat harcamalarının muhasebe birimi tarafından
        kaydedilmesi, onaylanması ve muhasebe fişi oluşturulması süreçlerini
        yöneten modül.
        
        Özellikler:
        - Seyahat kaydı oluşturma
        - Fiş/masraf kalemi girişi
        - İç onay mekanizması
        - Otomatik muhasebe fişi (account.move) oluşturma
        - QWeb PDF raporları
        - Pivot ve grafik analizleri
    """,
    'author': 'Travel Accounting Team',
    'website': '',
    'license': 'LGPL-3',
    'depends': [
        'account',
        'hr',
        'hr_expense',
        'mail',
        'base_setup',
    ],
    'data': [
        # Güvenlik dosyaları
        'security/res_groups.xml',
        'security/ir.model.access.csv',
        'security/record_rules.xml',
        # Veri dosyaları
        'data/ir_sequence_data.xml',
        'data/expense_category_data.xml',
        # Görünümler
        'views/travel_expense_category_views.xml',
        'views/travel_accounting_line_views.xml',
        'views/travel_accounting_record_views.xml',
        'views/menu_views.xml',
        # Raporlar
        'report/travel_accounting_report_action.xml',
        'report/travel_accounting_report.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
