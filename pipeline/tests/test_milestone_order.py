"""Tests of the order check of one track's deadlines."""

from datetime import date

from pipeline.adapters import milestone_order


def repair(dates, start, end, move_years=True):
    return milestone_order.repair(dates, start, end, move_years=move_years)


def test_dates_in_order_are_kept():
    dates = {"abstract": date(2027, 1, 5), "submission": date(2027, 1, 12), "notification": date(2027, 3, 1),
             "camera_ready": date(2027, 4, 1)}
    assert repair(dates, date(2027, 6, 1), date(2027, 6, 3)) == (dates, {}, {})


def test_whole_track_a_year_late_moves_back():
    # SSCI 2027 in February 2027 with every deadline in late 2027.
    dates = {"submission": date(2027, 9, 10), "notification": date(2027, 10, 19), "camera_ready": date(2027, 11, 10)}
    kept, moved, dropped = repair(dates, date(2027, 2, 14), date(2027, 2, 17))
    assert kept == {"submission": date(2026, 9, 10), "notification": date(2026, 10, 19),
                    "camera_ready": date(2026, 11, 10)}
    assert set(moved) == {"submission", "notification", "camera_ready"} and dropped == {}


def test_one_date_with_the_old_year_moves_forward():
    # CI2A 2027: notification and camera-ready typed with 2026.
    dates = {"submission": date(2026, 12, 15), "notification": date(2026, 1, 15), "camera_ready": date(2026, 2, 1)}
    kept, moved, dropped = repair(dates, date(2027, 3, 19), date(2027, 3, 21))
    assert kept == {"submission": date(2026, 12, 15), "notification": date(2027, 1, 15),
                    "camera_ready": date(2027, 2, 1)}
    assert set(moved) == {"notification", "camera_ready"} and dropped == {}


def test_date_that_cannot_fit_is_dropped():
    # IVPAI 2027: abstract two months after the paper deadline; a year
    # earlier it would be ten months before the paper, no abstract deadline.
    dates = {"abstract": date(2027, 3, 26), "submission": date(2027, 1, 26), "notification": date(2027, 2, 26)}
    kept, moved, dropped = repair(dates, date(2027, 5, 9), date(2027, 5, 11))
    assert kept == {"submission": date(2027, 1, 26), "notification": date(2027, 2, 26)}
    assert moved == {} and dropped == {"abstract": date(2027, 3, 26)}


def test_camera_ready_before_notification_is_dropped():
    # MobileCloud 2022: the camera-ready field repeats the paper deadline.
    dates = {"abstract": date(2022, 3, 31), "submission": date(2022, 4, 15), "notification": date(2022, 5, 17),
             "camera_ready": date(2022, 4, 15)}
    kept, _, dropped = repair(dates, date(2022, 8, 22), date(2022, 8, 25))
    assert "camera_ready" not in kept and dropped == {"camera_ready": date(2022, 4, 15)}


def test_without_moving_years_dates_are_only_dropped():
    dates = {"submission": date(2026, 12, 15), "notification": date(2026, 1, 15)}
    kept, moved, dropped = repair(dates, date(2027, 3, 19), None, move_years=False)
    assert kept == {"submission": date(2026, 12, 15)} and moved == {} and dropped == {"notification": date(2026, 1, 15)}
