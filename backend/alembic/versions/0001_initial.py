"""
Initial schema for AI-First CRM HCP Log Interaction Module
"""
from alembic import op
import sqlalchemy as sa
import sqlalchemy.dialects.postgresql as pg
import uuid

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'users',
        sa.Column('id', pg.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False),
        sa.Column('name', sa.String(255)),
        sa.Column('email', sa.String(255), unique=True),
        sa.Column('role', sa.String(50)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        'hcps',
        sa.Column('id', pg.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('specialty', sa.String(100)),
        sa.Column('hospital_clinic', sa.String(255)),
        sa.Column('city', sa.String(100)),
        sa.Column('email', sa.String(255), unique=True),
        sa.Column('phone', sa.String(30)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        'interactions',
        sa.Column('id', pg.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False),
        sa.Column('hcp_id', pg.UUID(as_uuid=True), sa.ForeignKey('hcps.id'), nullable=False),
        sa.Column('interaction_type', sa.Enum('Meeting', 'Call', 'Email', 'Conference', 'Virtual', name='interactiontypeenum'), nullable=False),
        sa.Column('date', sa.Date, nullable=False),
        sa.Column('time', sa.Time, nullable=False),
        sa.Column('attendees', pg.ARRAY(sa.Text)),
        sa.Column('topics_discussed', sa.Text),
        sa.Column('materials_shared', pg.JSONB),
        sa.Column('samples_distributed', pg.JSONB),
        sa.Column('sentiment', sa.Enum('Positive', 'Neutral', 'Negative', name='sentimentenum')),
        sa.Column('outcomes', sa.Text),
        sa.Column('follow_up_actions', sa.Text),
        sa.Column('ai_suggested_follow_ups', pg.JSONB),
        sa.Column('ai_summary', sa.Text),
        sa.Column('logged_via', sa.Enum('form', 'chat', name='loggedviaenum'), server_default='form'),
        sa.Column('created_by', sa.String(100)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

def downgrade():
    op.drop_table('interactions')
    op.drop_table('hcps')
    op.drop_table('users')
    op.execute('DROP TYPE IF EXISTS interactiontypeenum')
    op.execute('DROP TYPE IF EXISTS sentimentenum')
    op.execute('DROP TYPE IF EXISTS loggedviaenum')
