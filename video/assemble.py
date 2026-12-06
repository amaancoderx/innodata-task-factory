"""Join the narrated scenes and the live-run clip into the final video."""

import subprocess
from pathlib import Path

V = Path(__file__).resolve().parent
F = V / "frames"
order = ["s1", "s2", "s3", "s4", "s5", "s6", "live", "s7", "s8"]
lst = F / "final_list.txt"
lst.write_text("".join(f"file '{(F / (n + '.mp4')).as_posix()}'\n" for n in order))
out = V / "CodeRebels_TaskFactory_Demo.mp4"
# re-encode so clips with different encoder settings join cleanly
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(out)], check=True)
dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                     capture_output=True, text=True).stdout.strip()
print(out, dur, "s", round(out.stat().st_size / 1e6, 1), "MB")
