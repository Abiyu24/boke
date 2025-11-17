from odoo import models, fields, api, _
from odoo.exceptions import UserError

try:
    from num2words import num2words
except ImportError:
    _logger.warning("The num2words python library is not installed, amount-to-text features won't be fully available.")
    num2words = None


#class StockLot(models.Model):
 #   _inherit = 'stock.lot'

  #  expiration_date = fields.Datetime(string='Expiration Date')

class StockPicking(models.Model):
    _inherit = 'stock.picking'
    _description = 'Delivery'
    _order = "id desc"

    #line_ids = fields.One2many('stock.move', 'picking_id', string='Lines', compute='_compute_line_ids')
   # transfer_state = fields.Selection([
    #    ('draft', 'Draft'),
     #   ('confirm', 'Confirmed'),
      #  ('checked', 'Checked'),
       # ('approved', 'Approved'),
        #('cancel', 'Cancelled')
    #], string='Delivery Status', readonly=True, default='draft', tracking=True, copy=False)
    credit_sales_invoice_no = fields.Char(string='Credit Sales Invoice No')
    customer_ref = fields.Char(string="Customer's Ref")
    chamber = fields.Char(string='Chamber')
    identification_no = fields.Char(string='Identification No')
    sequence = fields.Integer(string='S/N')
    product_code = fields.Char(string='Code No.')
    # batch_no = fields.Char(string='Batch No.')
    lot_id = fields.Many2one(
        'stock.lot',
        string='Batch Number',
        domain="[('product_id', '=', product_id), ('company_id', '=', company_id)]",
        help="Select the batch number for this product."
    )
   # expiration_date = fields.Datetime(
        #string='Expiration Date',
        #compute='_compute_expiration_date',
        #store=True,
        #readonly=True,
     #   help="Expiration date of the selected batch."
   # )

    #@api.depends('lot_id.expiration_date')
    #def _compute_expiration_date(self):
     #   for record in self:
      #      record.expiration_date = record.lot_id.expiration_date if hasattr(record.lot_id,
                                      #                                        'expiration_date') else False
    expiration_date = fields.Datetime(
        string='Expiration Date',
        related='lot_id.expiration_date',
        store=True,
        readonly=True,
        help="Expiration date of the selected batch."
    )

    # Approval fields
    arranged_manager_id = fields.Many2one('res.users', string='Arranged by')
    checked_manager_id = fields.Many2one('res.users', string='Checked by')
    approved_manager_id = fields.Many2one('res.users', string='Approved by')
    receive_manager_id = fields.Many2one('res.users', string='Received by')

    # Date fields
    arranged_date = fields.Date(string='Arranged Date')
    checked_date = fields.Date(string='Checked Date')
    approved_date = fields.Date(string='Approved Date')
    receiver_date = fields.Date(string='Received Date')
    prepared_by = fields.Many2one('res.users', string="Prepared By", default=lambda self: self.env.user)
    # Signature fields
    receiver_signature = fields.Char(string='Receiver Signature')
    signature = fields.Char(string='Signature')

    # Delivery information
    driver_name = fields.Char(string='Driver Name')
    truck_plate_no = fields.Char(string='Truck Plate No')

    # Other fields
    remark = fields.Text(string="Remark")
    received_condition = fields.Selection([
        ('good', 'Good Condition'),
        ('damaged', 'Damaged'),
        ('partial', 'Partial Delivery')], string="Received Condition")

    # Computed fields
    transfer_count = fields.Integer(string='Transfer Count', compute='_compute_transfer_count')

   # def _compute_description(self):
    #    for move in self:
     #       move.description = move.name or move.product_id.display_name

    #def _compute_line_ids(self):
     #   for picking in self:
      #      picking.line_ids = picking.move_ids_without_package

   # @api.depends()  # or use nothing — depends is not really needed for static relations
    #def _compute_transfer_count(self):
     #   for picking in self:
      #      picking.transfer_count = self.env['delivery.order.transfer'].search_count([
       #         ('delivery_order_id', '=', picking.id)
        #    ])



class StockMove(models.Model):
    _inherit = 'stock.move'

    state_bool = fields.Boolean(string="State", default=True, required=True)

    # Make remark field more prominent
    remark = fields.Char(string="Detailed Remark", track_visibility='onchange')
    stock_move_id = fields.Many2one('stock.move', string='Related Stock Move')
    delivery_remark = fields.Char(string="Delivery Remarks")
    product_code = fields.Char(string="Code No.", store=True)
    lot_id = fields.Many2one('stock.lot', string='Batch Number',
                             domain="[('product_id', '=', product_id), ('company_id', '=', company_id)]",
                             help="Select the batch number for this product.")
    expiration_date = fields.Datetime(string='Expiration Date', related='lot_id.expiration_date', store=True,
                                      readonly=True,
                                      help="Expiration date of the selected batch.")
    #expiration_date = fields.Datetime(
     #   string='Expiration Date',
      #  compute='_compute_expiration_date',
       # store=True,
        #readonly=True,
       # help="Expiration date of the selected batch."
    #)

    #@api.depends('lot_id.expiration_date')
    #def _compute_expiration_date(self):
     #   for record in self:
      #      record.expiration_date = record.lot_id.expiration_date if hasattr(record.lot_id,
         #                                                                     'expiration_date') else False
    # product_code = fields.Char(string='Code No.')
    description = fields.Text(
        string="Description",
        store=True
    )
    total_price = fields.Float(string='Total Price', compute='_compute_total_price', store=True)
    amount_total = fields.Float(string="Amount Total")  # Add this only if needed
    amount_in_words = fields.Char(string="Amount in Words", compute="_compute_amount_in_words")
    checked_manager_id = fields.Many2one('res.users', string='Checked by')
    approved_manager_id = fields.Many2one('res.users', string='Approved by')

    @api.depends('amount_total')
    def _compute_amount_in_words(self):
        for rec in self:
            rec.amount_in_words = num2words(rec.amount_total, lang='en').capitalize() + " Birr Only"

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_total_price(self):
        for line in self:
            line.total_price = line.product_uom_qty * line.price_unit

    #def _compute_description(self):
     #   for move in self:
      #      move.description = move.name or move.product_id.display_name

    #def create_stock_move(self, picking_id):
     #   """Create a stock.move record from this transfer line"""
      #  self.ensure_one()
       # move = self.env['stock.move'].create({
        #    'name': self.product_id.display_name,
         #   'product_id': self.product_id.id,
          #  'product_uom_qty': self.product_qty,
           # 'product_uom': self.uom_id.id,
         #   'picking_id': picking_id.id,
         #   'location_id': picking_id.location_id.id,
          #  'location_dest_id': picking_id.location_dest_id.id,
          #  'remark': self.remark,
          #  'state_bool': self.state_bool,
          #  'delivery_order_transfer_id': self.request_id.id,
        #})
       # self.stock_move_id = move.id
       # return move


