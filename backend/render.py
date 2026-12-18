import os
import subprocess
import uuid
import tempfile
from pathlib import Path

def render_scene(manim_code) -> str:
    '''Give Manim code and return the filepath to the rendered video.'''
    with tempfile.TemporaryDirectory() as tmp_path:
        output_path = Path(__file__).resolve().parent.parent / 'rendered_videos'
        job_id = uuid.uuid4().hex
        video_path = output_path / f'{job_id}.mp4'
        code_path = output_path / f'{job_id}.py'
        output_path.mkdir(parents=True, exist_ok=True)
        code_path.write_text(manim_code, encoding='utf-8')
        
        res = subprocess.run(
            ['manim', '-ql', str(code_path), 'MyScene', '-o', video_path],
            cwd=tmp_path,
            capture_output=True, text=True,
            encoding='utf-8', errors='replace',
            env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
        )
        if res.returncode != 0:
            raise RuntimeError(f'Manim code failed to render:\n{res.stderr}')

    return str(video_path)