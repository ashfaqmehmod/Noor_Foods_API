"""add orders order_items and extend catalog schema

Revision ID: f93fbae91836
Revises: 2fe460406905
Create Date: 2026-12-10 12:24:02.547007

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f93fbae91836'
down_revision: Union[str, Sequence[str], None] = '2fe460406905'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema while preserving existing categories and products."""
    op.create_table(
        'orders',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('customer_name', sa.String(length=120), nullable=False),
        sa.Column('customer_email', sa.String(length=255), nullable=False),
        sa.Column('customer_phone', sa.String(length=30), nullable=False),
        sa.Column('total_amount', sa.Numeric(precision=12, scale=2), server_default='0.00', nullable=False),
        sa.Column('status', sa.String(length=20), server_default='Pending', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("status IN ('Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled')", name='ck_orders_valid_status'),
        sa.CheckConstraint('total_amount >= 0', name='ck_orders_total_non_negative'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_orders_created_at'), 'orders', ['created_at'], unique=False)
    op.create_index(op.f('ix_orders_id'), 'orders', ['id'], unique=False)
    op.create_index(op.f('ix_orders_status'), 'orders', ['status'], unique=False)

    op.create_table(
        'order_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('order_id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('unit_price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('subtotal', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.CheckConstraint('quantity > 0', name='ck_order_items_quantity_positive'),
        sa.CheckConstraint('subtotal >= 0', name='ck_order_items_subtotal_non_negative'),
        sa.CheckConstraint('unit_price >= 0', name='ck_order_items_unit_price_non_negative'),
        sa.ForeignKeyConstraint(['order_id'], ['orders.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_order_items_id'), 'order_items', ['id'], unique=False)
    op.create_index(op.f('ix_order_items_order_id'), 'order_items', ['order_id'], unique=False)
    op.create_index(op.f('ix_order_items_product_id'), 'order_items', ['product_id'], unique=False)

    op.add_column('categories', sa.Column('description', sa.Text(), nullable=True))
    op.add_column(
        'categories',
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

    # Preserve existing stock values by backfilling NULLs and renaming in_stock -> stock_quantity
    op.execute("UPDATE products SET in_stock = 0 WHERE in_stock IS NULL")
    op.alter_column(
        'products',
        'in_stock',
        new_column_name='stock_quantity',
        existing_type=sa.Integer(),
        nullable=False,
        server_default='0',
    )

    op.add_column(
        'products',
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.add_column(
        'products',
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.alter_column(
        'products',
        'description',
        existing_type=sa.VARCHAR(length=255),
        type_=sa.Text(),
        existing_nullable=True,
    )
    op.alter_column(
        'products',
        'price',
        existing_type=sa.INTEGER(),
        type_=sa.Numeric(precision=10, scale=2),
        existing_nullable=False,
    )
    op.alter_column(
        'products',
        'category_id',
        existing_type=sa.INTEGER(),
        nullable=False,
    )
    op.create_index(op.f('ix_products_category_id'), 'products', ['category_id'], unique=False)
    op.drop_constraint('products_category_id_fkey', 'products', type_='foreignkey')
    op.create_foreign_key(
        'products_category_id_fkey',
        'products',
        'categories',
        ['category_id'],
        ['id'],
        ondelete='RESTRICT',
    )
    op.create_check_constraint('ck_products_stock_non_negative', 'products', 'stock_quantity >= 0')
    op.create_check_constraint('ck_products_price_positive', 'products', 'price > 0')


def downgrade() -> None:
    """Revert schema changes while preserving stock quantities."""
    op.drop_constraint('ck_products_price_positive', 'products', type_='check')
    op.drop_constraint('ck_products_stock_non_negative', 'products', type_='check')
    op.drop_constraint('products_category_id_fkey', 'products', type_='foreignkey')
    op.create_foreign_key(
        'products_category_id_fkey',
        'products',
        'categories',
        ['category_id'],
        ['id'],
    )
    op.drop_index(op.f('ix_products_category_id'), table_name='products')
    op.alter_column(
        'products',
        'category_id',
        existing_type=sa.INTEGER(),
        nullable=True,
    )
    op.alter_column(
        'products',
        'price',
        existing_type=sa.Numeric(precision=10, scale=2),
        type_=sa.INTEGER(),
        existing_nullable=False,
    )
    op.alter_column(
        'products',
        'description',
        existing_type=sa.Text(),
        type_=sa.VARCHAR(length=255),
        existing_nullable=True,
    )
    op.drop_column('products', 'updated_at')
    op.drop_column('products', 'created_at')
    op.alter_column(
        'products',
        'stock_quantity',
        new_column_name='in_stock',
        existing_type=sa.Integer(),
        nullable=True,
        server_default=None,
    )

    op.drop_column('categories', 'created_at')
    op.drop_column('categories', 'description')

    op.drop_index(op.f('ix_order_items_product_id'), table_name='order_items')
    op.drop_index(op.f('ix_order_items_order_id'), table_name='order_items')
    op.drop_index(op.f('ix_order_items_id'), table_name='order_items')
    op.drop_table('order_items')

    op.drop_index(op.f('ix_orders_status'), table_name='orders')
    op.drop_index(op.f('ix_orders_id'), table_name='orders')
    op.drop_index(op.f('ix_orders_created_at'), table_name='orders')
    op.drop_table('orders')
