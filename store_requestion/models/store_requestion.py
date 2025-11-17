from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)



class StoreRequestionInherit(models.Model):
    _inherit = 'local.purchase.request'
    
    store_request_id = fields.Many2one('store.requestion.request', string="Store Request", readonly=True)
    show_create_rfq_button = fields.Boolean(string="Show Create RFQ Button", default=False)
    purchase_type = fields.Selection([
        ('local', 'Local Purchase'),
        ('direct', 'Direct Purchase'),
        ('foreign', 'Foreign Purchase'),
    ], string='Purchase Type', required=True, default='local')


class StoreRequestionInheritSiv(models.Model):
    _inherit = 'stock.picking'
           
    store_isue_voucher_id = fields.Many2one('store.requestion.request', string="Store Request", readonly=True, ondelete='set null')
    siv_reference = fields.Char(related='store_isue_voucher_id.name', string="SIV Reference", readonly=True, store=True)
    #siv_reference = fields.Char(related='store_issue_voucher_id.reference', string="SIV Reference", readonly=True,
                       #         store=True)

    @api.constrains('store_issue_voucher_id')
    def _check_store_issue_voucher_id(self):
        for record in self:
            if record.store_issue_voucher_id and not record.store_issue_voucher_id.exists():
                raise ValidationError(_("Invalid Store Request reference in Stock Picking."))
class StoreRequestion(models.Model):
    _name = 'store.requestion.request'
    _description = 'Store Request'
    _inherit = ["mail.thread", "mail.activity.mixin", "analytic.mixin"]
    _rec_name = 'reference' 

    
    name = fields.Char(string='Name')
    pr_ids = fields.One2many('local.purchase.request', 'store_request_id', string='PRS')
    siv_ids = fields.One2many('stock.picking', 'store_isue_voucher_id', string='SIVS')  
    pr_count = fields.Integer(string="", compute="_compute_pr_count")
    siv_count = fields.Integer(string="", compute="_compute_siv_count")
    reference = fields.Char(string='REFERENCE', required=True, copy=False, readonly=True,default=lambda self: _('New'))
    request_department = fields.Many2one('hr.department', string='Department', store=True, compute='_compute_request_department')
    requested_by = fields.Many2one('res.users', string="Requested By" , required=True)
    approved_by = fields.Many2one('res.users', string="Approved By")
    request_date = fields.Date(string='Request Date', default=fields.Date.today)
    line_ids = fields.One2many('store.requestion.request.line', 'store_request_line_id',
                               string='Products')
    
    pr_created = fields.Boolean(string="PR Created", default=False)
    siv_created = fields.Boolean(string="SIV Created", default=False)
    purpose = fields.Char(string="Purpose")
    reason_for_cancel = fields.Char(string="Reason For Cancel")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('dmapproved', 'Department Manager Approved'),
        ('smapproved', 'Store Manager Approved'),
        ('storekeeper', 'Store Kepeer'), 
        ('cancelled', 'Cancelled'),
    ], default='draft', string='Status',tracking=True)
    
    purchase_type = fields.Selection([
        ('local', 'Local Purchase'),
        ('direct', 'Direct Purchase'),
        ('foreign', 'Foreign Purchase'),
    ], string='Purchase Type', required=True, default='local')
    source_location_id = fields.Many2one(
        'stock.location', 
        string="Source Location", 
        default=lambda self: self.env['stock.location'].search([('name', '=', 'Physical Locations')], limit=1).id
    )
    destination_location_id = fields.Many2one(
        'stock.location', 
        string="Destination Location", 
        default=lambda self: self.env['stock.location'].search([('name', '=', 'Virtual Locations')], limit=1).id
    )
    
    stock_picking_id = fields.Many2one(
        'stock.picking.type', 
        string="Operation Type", 
        default=lambda self: self.env['stock.picking.type'].search([('name', '=', 'Internal Transfers')], limit=1).id)
    
    
    @api.model
    def create(self, vals):
        if vals.get('reference', _('New')) == _('New'):
            vals['reference'] = self.env['ir.sequence'].next_by_code('store.requestion.request') or _('New')
        return super(StoreRequestion, self).create(vals)
    
    
    # Reusable method to schedule activity
    def schedule_activity_for_group(self, group_xml_id, summary, note):
        """Schedule an activity for all users in the specified group."""
        group = self.env.ref(group_xml_id)
        for user in group.users:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id,
                summary=summary,
                note=note,
            )

    
    
    
    def action_submit(self):
        self.ensure_one()
        if not self.line_ids:
            raise ValidationError(_("Please add at least one product line before submitting the request."))
        self.write({'state': 'dmapproved'})
        self.schedule_activity_for_group(
            'store_requestion.group_store_purchase_request_department_manager',
            summary="Store  Request Submitted",
            note="A Store Request request has been submitted and requires review."
        )
        
    

    # Action to approve the request
    def action_approve(self):
        self.ensure_one()
        if not self.approved_by:
            self.write({'approved_by': self.env.user.id})
        self.write({'state': 'smapproved'})
        self.schedule_activity_for_group(
            'store_requestion.group_store_purchase_request_store_manager',
            summary="Store  Request Submitted",
            note="A Store Request request has been submitted and requires review."
        )
        
        
    
        
     # Action approve budget
    def action_pm_approve(self):
        self.ensure_one()
       

        # Update the state to 'pmapproved'
        self.write({'state': 'storekeeper'})
        self.schedule_activity_for_group(
            'store_requestion.group_store_purchase_request_store_kepeer',
            summary="Store  Request Submitted",
            note="A Store Request request has been submitted and requires review."
        )
        
    def action_cancel(self):
        self.ensure_one()
        self.write({'state': 'cancelled'})
        
     # Action to reset to draft
    def action_reset_to_draft(self):
        self.ensure_one()
        self.write({'state': 'draft'})

        
  
        
    @api.depends('requested_by')
    def _compute_request_department(self):
        """ Automatically compute the department based on the 'requested_by' user """
        for record in self:
            if record.requested_by:
                # Get the first department of the related employee(s) linked to the user
                employee = record.requested_by.employee_ids[:1]
                record.request_department = employee.department_id.id if employee else False

    
    show_create_pr_button = fields.Boolean(compute="_compute_show_create_pr_button", string="Show Create PR Button")
    show_create_siv_button = fields.Boolean(compute="_compute_show_create_siv_button", string="Show Create SIV Button")

   # def custom_create_function(self):
    #    self.ensure_one()
     #   if self.state != 'storekeeper':
      #      raise ValidationError(_("You Cannot Create a PR Which is Not Approved"))

        # Check if all product demands are greater than available stock
       # for line in self.line_ids:
        #    if line.quantity <= line.product_availability:
         #       raise ValidationError(_(
          #          "You cannot create a PR because product '%s' has enough stock (Stock: %.2f, Demand: %.2f)."
           #     ) % (line.product_id.display_name, line.product_availability, line.quantity))

        # Validate Many2one fields
       # if not self.requested_by or not self.requested_by.exists():
        #    raise ValidationError(_("Requested By user is invalid or does not exist."))
       # if self.approved_by and not self.approved_by.exists():
        #    raise ValidationError(_("Approved By user is invalid or does not exist."))
       # if self.request_department and not self.request_department.exists():
        #    raise ValidationError(_("Request Department is invalid or does not exist."))
       # if not self.exists():
        #    raise ValidationError(_("Current record does not exist."))

        # Create the PR record and copy fields, including date_from with debugging
       # pr_values = {
        #    'request_date': self.request_date,
         #   'requested_by': self.requested_by.id,
          #  'approved_by': self.approved_by.id if self.approved_by else False,
        #    'request_department': self.request_department.id if self.request_department else False,
         #   'purchase_type': self.purchase_type,
          #  'store_requestion_id': self.id,
       # }
    
        #pr = self.env['local.purchase.request'].create(pr_values)
        #for line in self.line_ids:
         #   self.env['local.purchase.request.line'].create({
          #      'request_id': pr.id,
           #     'product_id': line.product_id.id,
          #      'uom_id': line.uom_id.id,
           #     'quantity': line.quantity,
           # })

        #self.pr_created = True
    #def custom_create_function(self):
     #   self.ensure_one()

      #  if self.state != 'storekeeper':
       #     raise ValidationError(_("You cannot create a PR for a request that is not approved by the storekeeper."))

        # Check if all product demands are greater than available stock
        #for line in self.line_ids:
         #   if line.quantity <= line.product_availability:
          #      raise ValidationError(_(
           #         "You cannot create a PR because product '%s' has enough stock (Stock: %.2f, Demand: %.2f)."
            #    ) % (line.product_id.display_name, line.product_availability, line.quantity))

        # Create the PR record and copy fields
        #pr_values = {
         #   'request_date': self.request_date,
          #  'requested_by': self.requested_by.id,
           # 'approved_by': self.approved_by.id,
            #'request_department': self.request_department.id,
            #'purchase_type': self.purchase_type,
            #'store_requestion_id': self.id,
        #}

        #pr = self.env['local.purchase.request'].create(pr_values)

        #for line in self.line_ids:
         #   self.env['local.purchase.request.line'].create({
          #      'request_id': pr.id,
           #     'product_id': line.product_id.id,
            #    'uom_id': line.uom_id.id,
             #   'quantity': line.quantity,
            #})

        #self.pr_created = True

    @api.depends('state', 'pr_ids')
    def _compute_show_create_pr_button(self):
        """ Compute whether the Create PR button should be shown """
        for record in self:
            record.show_create_pr_button = (record.state == 'approved')
            
    @api.depends('state', 'siv_ids')
    def _compute_show_create_siv_button(self):
        """ Compute whether the Create PR button should be shown """
        for record in self:
            record.show_create_siv_button = (record.state == 'approved')
    
    # Compute the count of related PRs
    @api.depends('pr_ids')
    def _compute_pr_count(self):
        for record in self:
            record.pr_count = len(record.pr_ids)
            
     # Compute the count of related SIVs
    @api.depends('siv_ids')
    def _compute_siv_count(self):
        for record in self:
            record.siv_count = len(record.siv_ids)

    # Override the create function to generate a unique reference if not provided
    #def custom_create_function(self):
     #   self.ensure_one()

      #  if self.state != 'storekeeper':
       #     raise ValidationError(_("You Cannot Create a PR Which is Not Approved"))

      #  pr_values = {
       #     'request_date': self.request_date,
        #    'requested_by': self.requested_by.id,
         #   'approved_by': self.approved_by.id,
          #  'request_department': self.request_department.id,
           # 'purchase_type': self.purchase_type,
          #  'store_request_id': self.id,
       # }

      #  pr = self.env['local.purchase.request'].create(pr_values)

       # for line in self.line_ids:
        #    self.env['local.purchase.request.line'].create({
         #       'request_id': pr.id,
          #      'product_id': line.product_id.id,
           #     'uom_id': line.uom_id.id,
            #    'quantity': line.quantity,
           # })

        #self.pr_created = True
    def custom_create_function(self):
        self.ensure_one()

        if self.state != 'storekeeper':
            raise ValidationError(_("You cannot create a PR for a request that is not approved by the storekeeper."))

        pr_line_vals = []

        for line in self.line_ids:
            stock = line.product_availability
            requested_qty = line.quantity

            if stock >= requested_qty:
                raise ValidationError(_(
                    "You cannot create a PR because product '%s' has enough stock (Stock: %.2f, Demand: %.2f). "
                    "Use internal transfer instead."
                ) % (line.product_id.display_name, stock, requested_qty))

            elif stock == 0:
                # No stock, full PR
                pr_line_vals.append({
                    'product_id': line.product_id.id,
                    'uom_id': line.uom_id.id,
                    'quantity': requested_qty,
                })
            else:
                # Partial stock — PR for shortfall
                shortfall_qty = requested_qty - stock
                pr_line_vals.append({
                    'product_id': line.product_id.id,
                    'uom_id': line.uom_id.id,
                    'quantity': shortfall_qty,
                })

        if not pr_line_vals:
            raise ValidationError(_("All requested products have enough stock. No need to create a purchase request."))

        # Create PR record
        pr = self.env['local.purchase.request'].create({
            'request_date': self.request_date,
            'requested_by': self.requested_by.id,
            'approved_by': self.approved_by.id,
            'request_department': self.request_department.id,
            'purchase_type': self.purchase_type,
            'store_request_id': self.id,
        })

        # Create PR lines
        for line_vals in pr_line_vals:
            line_vals['request_id'] = pr.id
            self.env['local.purchase.request.line'].create(line_vals)

        self.pr_created = True


    #def custom_create_function(self):
        #self.ensure_one()
        
        #if self.state != 'storekeeper':
       #     raise ValidationError(_("You Cannot Create a PR Which is Not Approved"))

       # # Create the PR record and copy fields
       # pr_values = {
          #  'request_date': self.request_date,
         #   'requested_by': self.requested_by.id,
          #  'approved_by': self.approved_by.id,
         #   'request_department' : self.request_department.id,
        #    'purchase_type' : self.purchase_type,
       #     'store_requestion_id': self.id,  # Link to the purchase request
   # }

    ##    pr = self.env['local.purchase.request'].create(pr_values)

        # Copy line items from the purchase request to the PR, including the UOM and quantity
      #  for line in self.line_ids:
         #   self.env['local.purchase.request.line'].create({
           #     'request_id': pr.id,
            #    'product_id': line.product_id.id,
              #  'uom_id': line.uom_id.id,  # Copy the UOM from the purchase request line
           #     'quantity': line.quantity,  # Copy the quantity from the purchase request line
       # })

        # Mark the purchase request as having an PR created
      #  self.pr_created = True

    # Action to return the list of related PRs
    def return_list(self):
        self.ensure_one()
        
        # Check if there are any related Purchase Orders
        pr_count = self.env['local.purchase.request'].search_count([('store_request_id', '=', self.id)])

        if pr_count == 0:
            # Raise an error if no related Purchase Orders are found
            raise UserError(_("There are no PR created yet."))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related PRs',
            'res_model': 'local.purchase.request',
            'view_mode': 'tree,form',
            'domain': [('store_request_id', '=', self.id)],  # Filter by related purchase request
            'target': 'current',
        }

    def action_create_siv(self):
        """
        Create an SIV (Stock Issue Voucher) from the store request.
        """
        self.ensure_one()

        if self.state != 'storekeeper':
            raise ValidationError(_("You can only create an SIV when the request is approved by the storekeeper."))

        # Validation: check stock availability
        for line in self.line_ids:
            stock = line.product_availability
            requested_qty = line.quantity

            if stock == 0:
                raise ValidationError(_(
                    "Cannot create SIV for product '%s' because stock is zero. "
                    "Please create a purchase request instead."
                ) % line.product_id.display_name)

            elif stock < requested_qty:
                _logger.warning(
                    "Partial stock for product '%s': Stock: %.2f, Demand: %.2f",
                    line.product_id.display_name, stock, requested_qty
                )

        # Create internal picking (SIV)
        picking_type = self.env.ref('stock.picking_type_internal', raise_if_not_found=True)

        siv = self.env['stock.picking'].create({
            'origin': self.reference or self.name,
            'location_id': self.source_location_id.id,
            'location_dest_id': self.destination_location_id.id,
            'picking_type_id': picking_type.id,
            'scheduled_date': fields.Datetime.now(),
            'store_isue_voucher_id': self.id,  # Custom link, if defined
        })

        for line in self.line_ids:
            self.env['stock.move'].create({
                'picking_id': siv.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity,
                'product_uom': line.uom_id.id,
                'location_id': self.source_location_id.id,
                'location_dest_id': self.destination_location_id.id,
                'name': line.product_id.name or _("No Description"),
            })

        self.siv_created = True
        
    #def action_create_siv(self):
     #   """
      #  Create an SIV (Stock Issue Voucher) from the store request request.
       # """
      #  self.ensure_one()

      #  if self.state != 'storekeeper':
       #     raise ValidationError(_("You cannot create an SIV for a request that is not done."))

        ## Prepare the SIV (Stock Picking) record values
       # siv_values = {
        #    'origin': self.reference,
         #   'location_id': self.source_location_id.id,  # Source location
        #    'location_dest_id': self.destination_location_id.id,  # Destination location
        #    'picking_type_id': self.env.ref('stock.picking_type_internal').id,  # Internal transfer picking type
         #   'store_isue_voucher_id': self.id,  # Link to the store request request
        #}

       # siv = self.env['stock.picking'].create(siv_values)

        # Copy request lines to stock moves in the new SIV
       # for line in self.line_ids:
        #    self.env['stock.move'].create({
         #       'picking_id': siv.id,
          #      'product_id': line.product_id.id,
           #     'product_uom_qty': line.quantity,  # Quantity requested
            #    'product_uom': line.uom_id.id,  # UoM for the product
             #   'location_id': self.source_location_id.id,  # Source location
            #    'location_dest_id': self.destination_location_id.id,  # Destination location
            #    'name': line.product_id.name or _("No Description"),  # Description of the move
           # })

        # Mark the request as having an SIV created
        #self.siv_created = True

    def action_view_created_siv(self):
        """
        View the SIVs (Stock Issue Vouchers) linked to this store request request.
        """
        self.ensure_one()

        # Check if there are any related SIVs
        siv_count = self.env['stock.picking'].search_count([('store_isue_voucher_id', '=', self.id)])

        if siv_count == 0:
            raise UserError(_("There are no SIVs created yet."))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Related SIVs',
            'res_model': 'stock.picking',
            'view_mode': 'tree,form',
            'domain': [('store_isue_voucher_id', '=', self.id)],  # Filter by related request
            'target': 'current',
        }




class StoreRequestionLine(models.Model):
    _name = 'store.requestion.request.line'
    _description = 'Store Request Line'

    store_request_line_id = fields.Many2one('store.requestion.request', string='Request Reference', ondelete='cascade')
    state = fields.Selection(related='store_request_line_id.state', string='Request State', store=True, readonly=True)
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Demand', required=True,)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True, readonly=True)
    budgetary_position = fields.Many2one('account.budget.post', string="Budget Category")   
    product_availability = fields.Float(string="Stock Balance", compute='_compute_product_availability', readonly=True)

    


    #@api.depends('product_id', 'store_request_line_id.source_location_id')
    #def _compute_product_availability(self):
     #   for record in self:
      #      product = record.product_id
       #     location = record.store_request_line_id.source_location_id

          #  if product and location:
           #     # Use with_context to get on-hand qty at the given location
            #    qty_available = product.with_context({'location': location.id}).qty_available
             #   record.product_availability = qty_available
           # else:
            #    record.product_availability = 0.0

    @api.depends('product_id', 'store_request_line_id.source_location_id')
    def _compute_product_availability(self):
        for record in self:
            product = record.product_id
            location = record.store_request_line_id.source_location_id

            if product and location:
                # Use the correct method to get quantity in specific location
                qty_available = product.with_company(
                    self.env.company
                ).with_context(
                    location=location.id
                ).qty_available

                record.product_availability = qty_available
            else:
                record.product_availability = 0.0

    @api.depends('product_id')
    def _compute_uom_id(self):
        for rec in self:
            if rec.product_id:
                rec.uom_id = rec.product_id.uom_id
            else:
                rec.uom_id = False 
    @api.constrains('quantity')
    def _check_quantity(self):
        for line in self:
            if line.quantity < 0:
                raise ValidationError(_("The quantity of the product must be greater than zero."))
            
    def unlink(self):
        for line in self:
            if line.request_id.state != 'draft':
                raise ValidationError(_("You can only delete lines when the PR is in draft state."))
        return super(StoreRequestionLine, self).unlink()
    
   
class SlowMovingProductsReport(models.Model):
    _name = 'inventory.slow.moving.report'
    _description = 'Slow Moving Products Report'
    _rec_name = 'product_id'
    _auto = False  # This is a report model; no physical table in the database

    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    last_movement_date = fields.Date(string='Last Movement Date', readonly=True)
    days_since_last_movement = fields.Integer(string='Days Since Last Movement', readonly=True)
    default_code = fields.Char(string='Reference', readonly=True)

    def init(self):
        # Create the SQL query for the report
        query = """
        CREATE OR REPLACE VIEW inventory_slow_moving_report AS (
            SELECT
                row_number() OVER () AS id,
                pp.id AS product_id,  
                pp.default_code AS default_code,  
                MAX(
                    COALESCE(
                        sm.date,  -- Date from stock movements
                        po.date_order  -- Date from purchase orders
                    )
                ) AS last_movement_date,
                DATE_PART('day', CURRENT_DATE - MAX(
                    COALESCE(
                        sm.date,
                        po.date_order
                    )
                )) AS days_since_last_movement
            FROM
                product_product pp
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN product_category pc ON pt.categ_id = pc.id
            LEFT JOIN stock_quant sq ON pp.id = sq.product_id
            LEFT JOIN stock_move sm ON sm.product_id = pp.id AND sm.state = 'done'
            LEFT JOIN stock_location sl ON sm.location_id = sl.id
            LEFT JOIN stock_warehouse sw ON sl.warehouse_id = sw.id
            LEFT JOIN purchase_order_line pol ON pol.product_id = pp.id
            LEFT JOIN purchase_order po ON pol.order_id = po.id AND po.state IN ('purchase', 'done')
            WHERE
                pt.type != 'service'  -- Exclude service-type products
                AND pt.active = True  -- Exclude archived products
            GROUP BY
                pp.id
        );
        """
        self.env.cr.execute(query)

    @api.model
    def notify_slow_moving_products(self):
        threshold = int(self.env['ir.config_parameter'].sudo().get_param('slow_moving_days', 30))
        slow_moving_products = self.search([('days_since_last_movement', '>=', threshold)])
        if slow_moving_products:
            # Logic to send notification or email
            message = "The following products are classified as slow-moving:\n" + \
                      "\n".join([product.product_id.display_name for product in slow_moving_products])
            self.env['mail.message'].create({
                'subject': 'Slow-Moving Products Alert',
                'body': message,
                'model': 'inventory.slow.moving.report',
            })

