from __future__ import annotations

import secrets
from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _gen_token() -> str:
    return secrets.token_urlsafe(8)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tg_id: Mapped[int] = mapped_column(
        BigInteger, unique=True, index=True, nullable=False
    )
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    friend_code: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, default=_gen_token, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    wishlists: Mapped[list[Wishlist]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    wishes: Mapped[list[Wish]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan",
        foreign_keys="Wish.owner_id",
    )
    folders: Mapped[list[WishFolder]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )

    @property
    def full_name(self) -> str:
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name

    @property
    def display_label(self) -> str:
        if self.username:
            return f"{self.full_name} (@{self.username})"
        return self.full_name


class Wishlist(Base):
    __tablename__ = "wishlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    share_token: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, default=_gen_token, nullable=False
    )
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sections_at_end: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    sections_every_page: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    owner: Mapped[User] = relationship(back_populates="wishlists")
    items: Mapped[list[WishlistItem]] = relationship(
        back_populates="wishlist", cascade="all, delete-orphan"
    )
    sections: Mapped[list[WishlistSection]] = relationship(
        back_populates="wishlist", cascade="all, delete-orphan"
    )


class Wish(Base):
    __tablename__ = "wishes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    photo_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_fulfilled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reserved_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    owner: Mapped[User] = relationship(
        back_populates="wishes", foreign_keys=[owner_id]
    )
    fields: Mapped[list[WishField]] = relationship(
        back_populates="wish",
        cascade="all, delete-orphan",
        order_by="WishField.position.asc(), WishField.id.asc()",
    )
    wishlist_links: Mapped[list[WishlistItem]] = relationship(
        back_populates="wish", cascade="all, delete-orphan"
    )
    folder_links: Mapped[list[WishFolderItem]] = relationship(
        back_populates="wish", cascade="all, delete-orphan"
    )
    section_links: Mapped[list[WishlistSectionItem]] = relationship(
        back_populates="wish", cascade="all, delete-orphan"
    )


class WishField(Base):
    """Произвольная характеристика желания, которую добавляет сам пользователь."""

    __tablename__ = "wish_fields"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wish_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    wish: Mapped[Wish] = relationship(back_populates="fields")


class WishlistItem(Base):
    __tablename__ = "wishlist_items"
    __table_args__ = (
        UniqueConstraint("wishlist_id", "wish_id", name="uq_wishlist_wish"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wishlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishlists.id", ondelete="CASCADE"), index=True, nullable=False
    )
    wish_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    wishlist: Mapped[Wishlist] = relationship(back_populates="items")
    wish: Mapped[Wish] = relationship(back_populates="wishlist_links")


class WishlistSection(Base):
    """Папка внутри вишлиста: её видят и владелец, и друзья.

    Желание может лежать в нескольких папках одного вишлиста.
    """

    __tablename__ = "wishlist_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wishlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishlists.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    wishlist: Mapped[Wishlist] = relationship(back_populates="sections")
    items: Mapped[list[WishlistSectionItem]] = relationship(
        back_populates="section", cascade="all, delete-orphan"
    )


class WishlistSectionItem(Base):
    __tablename__ = "wishlist_section_items"
    __table_args__ = (
        UniqueConstraint("section_id", "wish_id", name="uq_section_wish"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("wishlist_sections.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    wish_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    section: Mapped[WishlistSection] = relationship(back_populates="items")
    wish: Mapped[Wish] = relationship(back_populates="section_links")


class WishFolder(Base):
    """Папка, в которую владелец группирует свои желания.

    Одно желание может лежать в нескольких папках одновременно.
    """

    __tablename__ = "wish_folders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    owner: Mapped[User] = relationship(back_populates="folders")
    items: Mapped[list[WishFolderItem]] = relationship(
        back_populates="folder", cascade="all, delete-orphan"
    )


class WishFolderItem(Base):
    __tablename__ = "wish_folder_items"
    __table_args__ = (
        UniqueConstraint("folder_id", "wish_id", name="uq_folder_wish"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    folder_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wish_folders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    wish_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    folder: Mapped[WishFolder] = relationship(back_populates="items")
    wish: Mapped[Wish] = relationship(back_populates="folder_links")


class Friendship(Base):
    __tablename__ = "friendships"
    __table_args__ = (
        UniqueConstraint("user_id", "friend_id", name="uq_user_friend"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    friend_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class ContactNickname(Base):
    """Персональный ник, который пользователь задаёт другому контакту."""

    __tablename__ = "contact_nicknames"
    __table_args__ = (
        UniqueConstraint("owner_id", "target_id", name="uq_owner_target_nickname"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    nickname: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class SharedWishlistAccess(Base):
    """Запоминает, какие вишлисты других людей открывал пользователь по ссылке."""

    __tablename__ = "shared_wishlist_access"
    __table_args__ = (
        UniqueConstraint("viewer_id", "wishlist_id", name="uq_viewer_wishlist"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    viewer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    wishlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishlists.id", ondelete="CASCADE"), index=True, nullable=False
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class WishlistAccessRestriction(Base):
    """Список пользователей, которым владелец ограничил доступ к конкретному вишлисту."""

    __tablename__ = "wishlist_access_restrictions"
    __table_args__ = (
        UniqueConstraint(
            "wishlist_id", "user_id", name="uq_wishlist_restricted_user"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wishlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wishlists.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
