"""What a delivery trade on NSE really costs, in rupees."""


def buy_cost(value, cfg):
    fees = value * (cfg.exchange_fee + cfg.sebi_fee)
    return value * (cfg.stt + cfg.stamp_duty) + fees * (1 + cfg.gst)


def sell_cost(value, cfg):
    fees = value * (cfg.exchange_fee + cfg.sebi_fee) + cfg.dp_fee
    return value * cfg.stt + fees * (1 + cfg.gst)
