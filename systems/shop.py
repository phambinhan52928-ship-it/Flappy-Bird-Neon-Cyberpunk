"""Skin catalog and purchase rules."""

from dataclasses import dataclass

from objects.bird import SKINS


@dataclass(frozen=True)
class PurchaseResult:
    success: bool
    balance: int
    owned_skins: tuple[str, ...]
    message: str


class Shop:
    @property
    def skin_ids(self) -> tuple[str, ...]:
        return tuple(SKINS)

    def purchase(
        self,
        skin_id: str,
        balance: int,
        owned_skins: list[str] | tuple[str, ...],
    ) -> PurchaseResult:
        if skin_id not in SKINS:
            raise ValueError(f"Unknown skin: {skin_id}")
        owned = tuple(dict.fromkeys(owned_skins))
        if skin_id in owned:
            return PurchaseResult(False, balance, owned, "Already owned")
        price = SKINS[skin_id].price
        if balance < price:
            return PurchaseResult(False, balance, owned, "Not enough coins")
        return PurchaseResult(
            True,
            balance - price,
            (*owned, skin_id),
            "Skin purchased",
        )