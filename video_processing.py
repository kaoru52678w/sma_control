from video_analysis import MarkerTracker, HSVInteractive

input_video = "/Users/kaoru/Projects/python_project/cockroach.mp4"

hsv_tuner = HSVInteractive(input_video)
hsv_tuner.run()