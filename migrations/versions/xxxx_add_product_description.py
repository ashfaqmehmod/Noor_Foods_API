"""add product description"""

from alembic import op
import sqlalchemy as sa

revision = "add_product_description"
down_revision = "574e11710034"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "products",
        sa.Column("description", sa.String(length=255), nullable=True)
    )


def downgrade():
    op.drop_column("products", "description")