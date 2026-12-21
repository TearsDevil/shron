from app.bot.feedback151 import feedback_invite
from app.bot.notifier import build_launch_keyboard


def test_feedback_keyboard_is_opt_in_and_does_not_change_play_button():
    launch = "https://shron-game.example"
    invite = "https://t.me/+localQA_1234"
    standard = build_launch_keyboard(launch)
    assert len(standard.inline_keyboard) == 1
    with_feedback = build_launch_keyboard(launch, feedback=feedback_invite(invite))
    assert with_feedback.inline_keyboard[0] == standard.inline_keyboard[0]
    feedback = with_feedback.inline_keyboard[1][0]
    assert feedback.url == invite and feedback.text == "Оставить отзыв"
    assert build_launch_keyboard("") is None
