import unittest

from ui.navigation import Navigator


class FakeFrame:
    def __init__(self):
        self.visible = False
        self.pack_calls = 0

    def pack(self, **kwargs):
        self.visible = True
        self.pack_calls += 1

    def pack_forget(self):
        self.visible = False


class FakeView:
    def __init__(self):
        self.frame = FakeFrame()
        self.refreshed = 0

    def refresh(self):
        self.refreshed += 1


class ViewWithoutRefresh:
    def __init__(self):
        self.frame = FakeFrame()


class NavigatorTests(unittest.TestCase):

    def setUp(self):
        self.home = FakeView()
        self.movements = FakeView()
        self.changes = []
        self.nav = Navigator(
            {"home": self.home, "movements": self.movements},
            on_change=self.changes.append,
        )

    def test_nothing_is_shown_at_first(self):
        self.assertIsNone(self.nav.current())
        self.assertFalse(self.home.frame.visible)

    def test_show_displays_one_view_and_refreshes_it(self):
        self.nav.show("home")
        self.assertTrue(self.home.frame.visible)
        self.assertEqual(self.home.refreshed, 1)
        self.assertEqual(self.nav.current(), "home")

    def test_switching_hides_the_previous_view(self):
        self.nav.show("home")
        self.nav.show("movements")
        self.assertFalse(self.home.frame.visible)
        self.assertTrue(self.movements.frame.visible)

    def test_every_visit_refreshes_the_view(self):
        self.nav.show("home")
        self.nav.show("movements")
        self.nav.show("home")
        self.assertEqual(self.home.refreshed, 2)
        self.assertEqual(self.movements.refreshed, 1)

    def test_showing_the_current_view_again_does_not_stack_it(self):
        self.nav.show("home")
        self.nav.show("home")
        self.assertEqual(self.home.frame.pack_calls, 1)
        self.assertEqual(self.home.refreshed, 2)
        self.assertTrue(self.home.frame.visible)

    def test_on_change_receives_the_view_name(self):
        self.nav.show("home")
        self.nav.show("movements")
        self.assertEqual(self.changes, ["home", "movements"])

    def test_unknown_view(self):
        with self.assertRaises(KeyError):
            self.nav.show("nope")
        self.assertIsNone(self.nav.current())

    def test_unknown_view_keeps_the_current_one(self):
        self.nav.show("home")
        with self.assertRaises(KeyError):
            self.nav.show("nope")
        self.assertEqual(self.nav.current(), "home")
        self.assertTrue(self.home.frame.visible)

    def test_view_without_refresh_is_fine(self):
        nav = Navigator({"plain": ViewWithoutRefresh()})
        nav.show("plain")
        self.assertEqual(nav.current(), "plain")

    def test_views_returns_every_view(self):
        self.assertEqual(self.nav.views(), [self.home, self.movements])

    def test_refresh_current_reloads_only_the_visible_view(self):
        self.nav.refresh_current()          # sin vista visible: no hace nada
        self.assertEqual(self.home.refreshed, 0)
        self.nav.show("movements")
        self.nav.refresh_current()
        self.assertEqual(self.movements.refreshed, 2)
        self.assertEqual(self.home.refreshed, 0)



    def test_names(self):
        self.assertEqual(self.nav.names(), ["home", "movements"])


if __name__ == "__main__":
    unittest.main()