from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class StockPickingReceipt(models.Model):
    _inherit = 'stock.picking'
    _description = 'Custom Receipt'
    _order = "id desc"

    # New fields for receipt
    #receipt_state = fields.Selection([
       # ('draft', 'Draft'),
        #('confirm', 'Confirmed'),
       # ('checked', 'Checked'),
       # ('approved', 'Approved'),
       # ('received', 'Received'),
       # ('cancel', 'Cancelled')
    #], string='Receipt Status', readonly=True, default='draft', tracking=True, copy=False)

    # Supplier information
    supplier_ref = fields.Char(string="Supplier's Reference")
    delivery_note_no = fields.Char(string='Delivery Note No')
    purchase_order_no = fields.Char(string='Purchase Order No')

    # Inspection fields
    inspected_by = fields.Many2one('res.users', string='Inspected by')
    inspected_date = fields.Date(string='Inspection Date')
    inspection_remarks = fields.Text(string='Inspection Remarks')

    # Quality control fields
    quality_check = fields.Boolean(string='Quality Check Passed')
    quality_check_by = fields.Many2one('res.users', string='Checked by')
    quality_check_date = fields.Date(string='Check Date')

    # Receiving fields
    received_by = fields.Many2one('res.users', string='Received by')
    received_date = fields.Date(string='Received Date')
    receiving_condition = fields.Selection([
        ('good', 'Good Condition'),
        ('damaged', 'Damaged'),
        ('partial', 'Partial Delivery')
    ], string="Receiving Condition")

    # Approval fields
    approved_by = fields.Many2one('res.users', string='Approved by')
    approved_date = fields.Date(string='Approval Date')

    # Document references
    invoice_number = fields.Char(string='Invoice Number')
    grn_number = fields.Char(string='GRN Number')

    # Batch/Serial number tracking
    #batch_serial_required = fields.Boolean(string='Batch/Serial Required', compute='_compute_batch_serial_required')

    # Computed fields
    total_items = fields.Integer(string='Total Items', compute='_compute_total_items')
    total_qty = fields.Float(string='Total Quantity', compute='_compute_total_qty')
    #total_price = fields.Float(string='Total Price', compute='_compute_total_price', store=True)
    # Computed fields
    #total_items = fields.Integer(string='Total Items', compute='_compute_total_items')
    #total_qty = fields.Float(string='Total Quantity', compute='_compute_total_qty')
    #total_price = fields.Float(string='Total Price', compute='_compute_total_price', store=True)

    #@api.depends('move_ids_without_package.product_uom_qty', 'move_ids_without_package.price_unit')
    #def _compute_total_price(self):
     #   for picking in self:
      #      total = sum(
       #         (move.product_uom_qty or 0.0) * (move.price_unit or 0.0) for move in picking.move_ids_without_package)
        #    picking.total_price = total

    #def _compute_batch_serial_required(self):
     #   for picking in self:
      #      picking.batch_serial_required = any(
       #         move.product_id.tracking != 'none'
        #        for move in picking.move_ids_without_package
         #   )

    def _compute_total_items(self):
        for picking in self:
            picking.total_items = len(picking.move_ids_without_package)

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_total_price(self):
        for line in self:
            line.total_price = line.product_uom_qty * line.price_unit
   # amount_total = fields.Float(string="Total Amount", compute='_compute_amount_total', store=True)

    #@api.depends('move_ids_without_package.quantity_done', 'move_ids_without_package.product_id.standard_price')
  #  def _compute_amount_total(self):
      #  for picking in self:
        #    total = sum(
         #       move.quantity_done * move.product_id.standard_price for move in picking.move_ids_without_package if
          #      move.quantity_done and move.product_id.standard_price)
          #  picking.amount_total = total

    #def _compute_batch_serial_required(self):
     #   for picking in self:
      #      picking.batch_serial_required = any(
       #         move.product_id.tracking != 'none'
        #        for move in picking.move_ids_without_package
         #   )

    #def _compute_total_items(self):
     #   for picking in self:
      #      picking.total_items = len(picking.move_ids_without_package)

    #def _compute_total_qty(self):
     #   for picking in self:
      #      picking.total_qty = sum(move.product_uom_qty for move in picking.move_ids_without_package)

    # State transition methods
#    def action_confirm_receipt(self):
 #       self.ensure_one()
  #      if not self.move_ids_without_package:
   #         raise UserError(_("There should be at least one item to confirm the receipt."))
     #   self.receipt_state = 'confirm'

    #def action_check_receipt(self):
     #   if not self.env.user.has_group('stock.group_stock_manager'):
      #      raise UserError('Only inventory managers can check receipts.')
       # self.ensure_one()
        #self.receipt_state = 'checked'
        #self.checked_by = self.env.user
        #self.checked_date = fields.Date.today()

    #def action_approve_receipt(self):
     #   if not self.env.user.has_group('stock.group_stock_manager'):
      #      raise UserError('Only inventory managers can approve receipts.')
       # self.ensure_one()
       # self.receipt_state = 'approved'
        #self.approved_by = self.env.user
        #self.approved_date = fields.Date.today()

    #def action_receive_receipt(self):
       # self.ensure_one()
        #self.receipt_state = 'received'
       #self.received_by = self.env.user
       # self.received_date = fields.Date.today()

    #def action_cancel_receipt(self):
     #   self.ensure_one()
      #  self.receipt_state = 'cancel'

   # def action_reset_to_draft(self):
    #    self.ensure_one()
     #   self.receipt_state = 'draft'

class StockMoveReceipt(models.Model):
    _inherit = 'stock.move'

    batch_serial_required = fields.Boolean(string='Batch/Serial Required', compute='_compute_batch_serial_required')
    total_price = fields.Float(string='Total Price', compute='_compute_total_price', store=True)

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_total_price(self):
        for line in self:
            line.total_price = line.product_uom_qty * line.price_unit

    def _compute_batch_serial_required(self):
        for picking in self:
            # Access move fields directly
            for move in picking.move_lines:  # or move_ids in newer versions
                # Your logic using move fields
                print(move.product_id, move.quantity_done)