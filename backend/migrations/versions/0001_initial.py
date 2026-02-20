"""Create initial tables

Revision ID: 0001_initial
Revises:
Create Date: 2026-02-20
"""
from alembic import op
import sqlalchemy as sa
import geoalchemy2

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # plants
    op.create_table(
        'plants',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source_id', sa.String(100), nullable=True, index=True),
        sa.Column('species_raw', sa.String(200), nullable=False),
        sa.Column('species_normalized', sa.String(200), nullable=True),
        sa.Column('allergen_type', sa.String(100), nullable=True),
        sa.Column('address_raw', sa.Text(), nullable=True),
        sa.Column('count', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('location', geoalchemy2.types.Geometry('POINT', srid=4326), nullable=True),
        sa.Column('bloom_start_month', sa.Integer(), nullable=True),
        sa.Column('bloom_end_month', sa.Integer(), nullable=True),
        sa.Column('bloom_peak_temp', sa.Float(), nullable=True),
        sa.Column('geocoded', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('needs_review', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('idx_plants_location', 'plants', ['location'], postgresql_using='gist')
    op.create_index('idx_plants_allergen', 'plants', ['allergen_type'])

    # mowing_schedules
    op.create_table(
        'mowing_schedules',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source_id', sa.String(100), nullable=True),
        sa.Column('area_name', sa.String(300), nullable=True),
        sa.Column('polygon', geoalchemy2.types.Geometry('POLYGON', srid=4326), nullable=True),
        sa.Column('mow_dates', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    # weather_snapshots
    op.create_table(
        'weather_snapshots',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('recorded_at', sa.DateTime(), nullable=False),
        sa.Column('lat', sa.Float(), nullable=False),
        sa.Column('lon', sa.Float(), nullable=False),
        sa.Column('temp', sa.Float(), nullable=True),
        sa.Column('humidity', sa.Integer(), nullable=True),
        sa.Column('wind_speed', sa.Float(), nullable=True),
        sa.Column('wind_deg', sa.Integer(), nullable=True),
        sa.Column('weather_code', sa.Integer(), nullable=True),
        sa.Column('weather_condition', sa.String(50), nullable=True),
        sa.Column('w_weather', sa.Float(), nullable=True),
    )
    op.create_index('idx_weather_recorded_at', 'weather_snapshots', ['recorded_at'])

    # hex_cells
    op.create_table(
        'hex_cells',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('h3_index', sa.String(20), unique=True, nullable=False),
        sa.Column('center', geoalchemy2.types.Geometry('POINT', srid=4326)),
        sa.Column('boundary', geoalchemy2.types.Geometry('POLYGON', srid=4326)),
        sa.Column('p_birch', sa.Float(), nullable=False, server_default='0'),
        sa.Column('p_alder', sa.Float(), nullable=False, server_default='0'),
        sa.Column('p_ash', sa.Float(), nullable=False, server_default='0'),
        sa.Column('p_grass', sa.Float(), nullable=False, server_default='0'),
        sa.Column('p_wormwood', sa.Float(), nullable=False, server_default='0'),
        sa.Column('p_ragweed', sa.Float(), nullable=False, server_default='0'),
        sa.Column('p_total', sa.Float(), nullable=False, server_default='0'),
        sa.Column('last_calculated', sa.DateTime(), nullable=True),
    )
    op.create_index('idx_hex_h3', 'hex_cells', ['h3_index'])
    op.create_index('idx_hex_center', 'hex_cells', ['center'], postgresql_using='gist')

    # user_reports
    op.create_table(
        'user_reports',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('report_type', sa.String(50), nullable=False),
        sa.Column('allergen_type', sa.String(100), nullable=True),
        sa.Column('location', geoalchemy2.types.Geometry('POINT', srid=4326)),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('photo_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
    )
    op.create_index('idx_reports_expires', 'user_reports', ['expires_at'])
    op.create_index('idx_reports_location', 'user_reports', ['location'], postgresql_using='gist')


def downgrade() -> None:
    op.drop_table('user_reports')
    op.drop_table('hex_cells')
    op.drop_table('weather_snapshots')
    op.drop_table('mowing_schedules')
    op.drop_table('plants')
