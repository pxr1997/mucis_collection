from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import os
import yt_dlp
import mutagen
from mutagen.mp3 import MP3
from mutagen.easyid3 import EasyID3
import threading
import time
import ffmpeg
from ffmpeg_utils import FFmpegProcessor
from background_tasks import init_task_manager, submit_background_task

# 从.env 文件中获取SECRET_KEY
SECRET_KEY = os.getenv('SECRET_KEY')
SQLALCHEMY_DATABASE_URI = os.getenv('SQLALCHEMY_DATABASE_URI')
app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///music_player.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 音频文件存储配置
app.config['AUDIO_FOLDER'] = 'audio_files'
app.config['MAX_FILE_SIZE'] = 100 * 1024 * 1024  # 100MB
app.config['SUPPORTED_FORMATS'] = ['mp3', 'm4a', 'webm', 'ogg']

# 确保音频文件夹存在
os.makedirs(app.config['AUDIO_FOLDER'], exist_ok=True)

def check_ffmpeg():
    """检查FFmpeg是否可用"""
    try:
        import subprocess
        import platform
        
        # 首先尝试使用项目内的FFmpeg
        project_ffmpeg = os.path.join('ffmpeg', 'bin', 'ffmpeg.exe' if platform.system() == 'Windows' else 'ffmpeg')
        if os.path.exists(project_ffmpeg):
            print(f"使用项目内FFmpeg: {project_ffmpeg}")
            result = subprocess.run([project_ffmpeg, '-version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return True, project_ffmpeg
        
        # 如果项目内没有，尝试系统FFmpeg
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("使用系统FFmpeg")
            return True, 'ffmpeg'
            
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    
    print("FFmpeg未找到")
    return False, None

def get_ffmpeg_processor():
    """获取FFmpeg处理器实例"""
    ffmpeg_available, ffmpeg_path = check_ffmpeg()
    if ffmpeg_available:
        try:
            processor = FFmpegProcessor(ffmpeg_path if ffmpeg_path != 'ffmpeg' else None)
            print(f"✅ FFmpeg Python 处理器初始化成功")
            return processor
        except Exception as e:
            print(f"❌ FFmpeg Python 处理器初始化失败: {e}")
            return None
    else:
        print("⚠️ FFmpeg 不可用，无法使用高级音频处理功能")
        return None

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# 数据模型
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    playlists = db.relationship('Playlist', backref='user', lazy=True)

class Playlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    songs = db.relationship('Song', backref='playlist', lazy=True)

class Song(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    artist = db.Column(db.String(200))
    url = db.Column(db.String(500), nullable=False)
    duration = db.Column(db.String(10))
    file_path = db.Column(db.String(500))  # 本地音频文件路径
    file_size = db.Column(db.Integer)      # 文件大小（字节）
    audio_format = db.Column(db.String(20)) # 音频格式
    playlist_id = db.Column(db.Integer, db.ForeignKey('playlist.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 路由定义
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('用户名已存在')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('邮箱已被注册')
            return render_template('register.html')
        
        user = User(username=username, email=email, 
                   password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        
        flash('注册成功！请登录')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    playlists = Playlist.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', playlists=playlists)

@app.route('/playlist/<int:playlist_id>')
@login_required
def playlist_detail(playlist_id):
    playlist = Playlist.query.get_or_404(playlist_id)
    if playlist.user_id != current_user.id:
        flash('无权访问此歌单')
        return redirect(url_for('dashboard'))
    
    return render_template('playlist_detail.html', playlist=playlist)

@app.route('/create_playlist', methods=['POST'])
@login_required
def create_playlist():
    name = request.form['name']
    if name:
        playlist = Playlist(name=name, user_id=current_user.id)
        db.session.add(playlist)
        db.session.commit()
        flash('歌单创建成功')
    return redirect(url_for('dashboard'))

@app.route('/delete_playlist/<int:playlist_id>')
@login_required
def delete_playlist(playlist_id):
    playlist = Playlist.query.get_or_404(playlist_id)
    if playlist.user_id != current_user.id:
        flash('无权删除此歌单')
        return redirect(url_for('dashboard'))
    
    db.session.delete(playlist)
    db.session.commit()
    flash('歌单删除成功')
    return redirect(url_for('dashboard'))

@app.route('/add_song', methods=['POST'])
@login_required
def add_song():
    url = request.form['url']
    playlist_id = request.form['playlist_id']
    
    playlist = Playlist.query.get_or_404(playlist_id)
    if playlist.user_id != current_user.id:
        return jsonify({'error': '无权访问此歌单'}), 403
    
    try:
        # 先提取音乐信息
        song_info = extract_song_info(url)
        if not song_info:
            return jsonify({'error': '无法从该URL提取音乐信息'}), 400
        
        # 创建歌曲记录
        song = Song(
            title=song_info['title'],
            artist=song_info['artist'],
            url=url,
            duration=song_info.get('duration', '未知'),
            playlist_id=playlist_id
        )
        db.session.add(song)
        db.session.commit()
        
        # 使用任务管理器提交下载任务
        submit_background_task(download_audio_task, url, song.id)
        
        return jsonify({
            'success': True, 
            'message': '歌曲添加成功，正在后台下载音频文件...',
            'song_id': song.id
        })
        
    except Exception as e:
        return jsonify({'error': f'添加歌曲失败: {str(e)}'}), 500

@app.route('/delete_song/<int:song_id>')
@login_required
def delete_song(song_id):
    song = Song.query.get_or_404(song_id)
    playlist = Playlist.query.get(song.playlist_id)
    
    if not playlist or playlist.user_id != current_user.id:
        flash('无权删除此歌曲')
        return redirect(url_for('dashboard'))
    
    db.session.delete(song)
    db.session.commit()
    flash('歌曲删除成功')
    return redirect(url_for('playlist_detail', playlist_id=playlist.id))

def extract_song_info(url):
    """使用yt-dlp从URL中提取音乐信息"""
    try:
        # 检查FFmpeg是否可用
        ffmpeg_available, ffmpeg_path = check_ffmpeg()
        
        if not ffmpeg_available:
            print("警告: FFmpeg未安装，将使用基本音频格式")
            # 不使用FFmpeg后处理器的配置
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': '%(title)s.%(ext)s',
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,  # 只提取信息，不下载
            }
        else:
            print(f"FFmpeg可用，将进行音频转换: {ffmpeg_path}")
            # 使用FFmpeg后处理器的配置
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': '%(title)s.%(ext)s',
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,  # 只提取信息，不下载
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'ffmpeg_location': ffmpeg_path if ffmpeg_path != 'ffmpeg' else None,
            }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # 提取视频信息
            info = ydl.extract_info(url, download=False)
            
            if not info:
                print(f"无法从URL提取信息: {url}")
                return None
            
            # 提取基本信息
            title = info.get('title', '未知歌曲')
            duration = info.get('duration', 0)
            artist = info.get('uploader', '未知艺术家')
            
            # 安全处理时长信息
            try:
                if duration and isinstance(duration, (int, float)) and duration > 0:
                    minutes = int(duration // 60)
                    seconds = int(duration % 60)
                    duration_str = f"{minutes:02d}:{seconds:02d}"
                else:
                    duration_str = "未知"
            except Exception as e:
                print(f"时长格式化失败: {e}, duration={duration}")
                duration_str = "未知"
            
            # 安全处理标题和艺术家信息
            try:
                title = str(title)[:100] if title else "未知歌曲"
                artist = str(artist)[:100] if artist else "未知艺术家"
            except Exception as e:
                print(f"标题或艺术家处理失败: {e}")
                title = "未知歌曲"
                artist = "未知艺术家"
            
            result = {
                'title': title,
                'artist': artist,
                'duration': duration_str,
                'duration_seconds': duration if isinstance(duration, (int, float)) else 0,
                'webpage_url': info.get('webpage_url', url),
                'thumbnail': info.get('thumbnail'),
                'view_count': info.get('view_count'),
                'like_count': info.get('like_count')
            }
            
            print(f"成功提取音乐信息: {title} - {artist} ({duration_str})")
            return result
            
    except Exception as e:
        print(f"yt-dlp提取音乐信息失败: {e}")
        print(f"错误类型: {type(e)}")
        print(f"错误详情: {str(e)}")
        return None

def download_audio(url, song_id):
    """下载音频文件到服务器"""
    try:
        print(f"开始下载音频: {url} -> song_id: {song_id}")
        
        # 创建歌曲专属文件夹
        song_folder = os.path.join(app.config['AUDIO_FOLDER'], str(song_id))
        os.makedirs(song_folder, exist_ok=True)
        print(f"创建文件夹: {song_folder}")
        
        # 检查FFmpeg是否可用
        ffmpeg_available, ffmpeg_path = check_ffmpeg()
        
        if not ffmpeg_available:
            print("警告: FFmpeg未安装，将下载原始音频格式")
            # 不使用FFmpeg后处理器的配置
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(song_folder, '%(title)s.%(ext)s'),
                'writethumbnail': True,
                'writesubtitles': False,
                'writeautomaticsub': False,
            }
        else:
            print(f"FFmpeg可用，将转换为MP3格式: {ffmpeg_path}")
            # 使用FFmpeg后处理器的配置
            ydl_opts = {
                'format': 'bestaudio[ext=mp3]/bestaudio',
                'outtmpl': os.path.join(song_folder, '%(title)s.%(ext)s'),
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'writethumbnail': True,
                'writesubtitles': False,
                'writeautomaticsub': False,
                'ffmpeg_location': ffmpeg_path if ffmpeg_path != 'ffmpeg' else None,
            }
        
        print("开始下载...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # 下载音频
            info = ydl.extract_info(url, download=True)
            print(f"下载完成，开始处理文件...")
            
            # 获取下载后的文件路径
            downloaded_file = ydl.prepare_filename(info)
            print(f"原始下载文件: {downloaded_file}")
            
            # 查找最终的音频文件
            final_audio_file = None
            if os.path.exists(downloaded_file):
                final_audio_file = downloaded_file
            else:
                # 查找转换后的mp3文件
                base_name = os.path.splitext(downloaded_file)[0]
                mp3_file = base_name + '.mp3'
                if os.path.exists(mp3_file):
                    final_audio_file = mp3_file
                    print(f"找到转换后的MP3文件: {mp3_file}")
                else:
                    # 在文件夹中查找任何音频文件
                    for file in os.listdir(song_folder):
                        if file.endswith(('.mp3', '.m4a', '.webm', '.ogg')):
                            final_audio_file = os.path.join(song_folder, file)
                            print(f"找到音频文件: {final_audio_file}")
                            break
            
            if not final_audio_file or not os.path.exists(final_audio_file):
                print(f"未找到音频文件，文件夹内容: {os.listdir(song_folder)}")
                return None
            
            # 获取文件信息
            file_size = os.path.getsize(final_audio_file)
            file_format = os.path.splitext(final_audio_file)[1][1:]
            print(f"文件信息: 大小={file_size}字节, 格式={file_format}")
            
            # 添加ID3标签（如果是MP3格式）
            if file_format.lower() == 'mp3':
                try:
                    audio = MP3(final_audio_file, ID3=EasyID3)
                    audio['title'] = info.get('title', '未知歌曲')
                    audio['artist'] = info.get('uploader', '未知艺术家')
                    audio['album'] = '音乐播放器'
                    audio.save()
                    print("ID3标签添加成功")
                except Exception as e:
                    print(f"添加ID3标签失败: {e}")
            
            result = {
                'file_path': final_audio_file,
                'file_size': file_size,
                'audio_format': file_format
            }
            
            print(f"下载完成: {result}")
            return result
            
    except Exception as e:
        print(f"下载音频失败: {e}")
        print(f"错误类型: {type(e)}")
        print(f"错误详情: {str(e)}")
        return None

def get_audio_file_path(song_id):
    """获取音频文件路径"""
    song_folder = os.path.join(app.config['AUDIO_FOLDER'], str(song_id))
    if os.path.exists(song_folder):
        for file in os.listdir(song_folder):
            if file.endswith(('.mp3', '.m4a', '.webm', '.ogg')):
                return os.path.join(song_folder, file)
    return None

def download_audio_task(url, song_id):
    """后台下载音频任务（在应用上下文中执行）"""
    try:
        print(f"🎵 开始后台下载任务: {url} -> song_id: {song_id}")
        
        # 下载音频文件
        download_result = download_audio(url, song_id)
        
        if download_result:
            # 更新数据库中的歌曲信息
            song = Song.query.get(song_id)
            if song:
                song.file_path = download_result['file_path']
                song.file_size = download_result['file_size']
                song.audio_format = download_result['audio_format']
                db.session.commit()
                print(f"✅ 歌曲 {song.title} 下载完成并更新数据库")
            else:
                print(f"❌ 歌曲 {song_id} 在数据库中未找到")
        else:
            print(f"❌ 歌曲下载失败: {url}")
            
    except Exception as e:
        print(f"❌ 后台下载任务失败: {e}")
        import traceback
        traceback.print_exc()

@app.route('/play/<int:song_id>')
@login_required
def play_song(song_id):
    """播放音频文件"""
    song = Song.query.get_or_404(song_id)
    playlist = Playlist.query.get(song.playlist_id)
    
    if not playlist or playlist.user_id != current_user.id:
        return jsonify({'error': '无权访问此歌曲'}), 403
    
    # 检查音频文件是否存在
    if not song.file_path or not os.path.exists(song.file_path):
        return jsonify({'error': '音频文件不存在，可能还在下载中'}), 404
    
    try:
        return send_file(
            song.file_path,
            mimetype='audio/mpeg',
            as_attachment=False,
            download_name=f"{song.title}.{song.audio_format}"
        )
    except Exception as e:
        return jsonify({'error': f'播放失败: {str(e)}'}), 500

@app.route('/song_status/<int:song_id>')
@login_required
def song_status(song_id):
    """获取歌曲下载状态"""
    song = Song.query.get_or_404(song_id)
    playlist = Playlist.query.get(song.playlist_id)
    
    if not playlist or playlist.user_id != current_user.id:
        return jsonify({'error': '无权访问此歌曲'}), 403
    
    status = {
        'id': song.id,
        'title': song.title,
        'artist': song.artist,
        'duration': song.duration,
        'downloaded': bool(song.file_path and os.path.exists(song.file_path)),
        'file_size': song.file_size,
        'audio_format': song.audio_format,
        'download_progress': '100%' if song.file_path else '0%'
    }
    
    return jsonify(status)

# 数据库初始化函数
def init_db():
    """初始化数据库"""
    with app.app_context():
        db.create_all()
        print("✅ 数据库初始化完成")


# 初始化后台任务管理器
init_task_manager(app)

# 主程序入口
if __name__ == '__main__':
    app.run(debug=True)
