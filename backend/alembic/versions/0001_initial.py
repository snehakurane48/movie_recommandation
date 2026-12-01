"""Initial database schema migration.

Revision ID: 0001_initial
Revises: 
Create Date: 2026-11-30 20:45:00
"""

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite


def upgrade():
    # users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("email", sa.String, nullable=False, unique=True, index=True),
        sa.Column("hashed_password", sa.String, nullable=False),
        sa.Column("display_name", sa.String, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )

    # movies table
    op.create_table(
        "movies",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("tmdb_id", sa.Integer, nullable=False, unique=True, index=True),
        sa.Column("title", sa.String, nullable=False, index=True),
        sa.Column("overview", sa.String, nullable=True),
        sa.Column("release_date", sa.Date, nullable=True),
        sa.Column("genres", sa.JSON, nullable=True),
        sa.Column("poster_path", sa.String, nullable=True),
        sa.Column("runtime", sa.Integer, nullable=True),
        sa.Column("rating_avg", sa.Float, nullable=True),
        sa.Column("rating_count", sa.Integer, nullable=True),
    )

    # ratings table
    op.create_table(
        "ratings",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("movie_id", sa.Integer, sa.ForeignKey("movies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "movie_id", name="uq_user_movie"),
    )

    # watchlist table
    op.create_table(
        "watchlist",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("movie_id", sa.Integer, sa.ForeignKey("movies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "movie_id", name="uq_watch_user_movie"),
    )

    # interactions table
    op.create_table(
        "interactions",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("movie_id", sa.Integer, sa.ForeignKey("movies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.Enum("view", "like", "dislike", name="interactiontype"), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "movie_id", "type", name="uq_interaction"),
    )


def downgrade():
    op.drop_table("interactions")
    op.drop_table("watchlist")
    op.drop_table("ratings")
    op.drop_table("movies")
    op.drop_table("users")
