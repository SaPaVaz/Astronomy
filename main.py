from base64 import b64decode
from binascii import Error as Base64Error
from errno import EADDRINUSE
from hashlib import pbkdf2_hmac, sha256
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import CookieError, SimpleCookie
import json
import os
from pathlib import Path
import re
import secrets
from threading import Lock
import time
from urllib.parse import unquote, urlsplit
import webbrowser


PROGRESS_PATH = Path(__file__).with_name("cosmic_quest_progress.json")
ACCOUNT_PROGRESS_DIR = Path(__file__).with_name("cosmic_quest_account_progress")
PROGRESS_LOCK = Lock()
MAX_GAME_LEVELS = 30
QUESTIONS_PER_LEVEL = 15
ACCOUNT_PATH = Path(__file__).with_name("cosmic_quest_accounts.json")
PROFILE_PHOTO_DIR = Path(__file__).with_name("profile_photos")
ACCOUNT_LOCK = Lock()
MUSIC_DIR = Path(__file__).with_name("music_library")
MUSIC_INDEX_PATH = Path(__file__).with_name("music_library.json")
MUSIC_LOCK = Lock()
APP_PORT = int(os.environ.get("ASTRONOMY_PORT", "8765"))
SESSION_MAX_AGE = 30 * 24 * 60 * 60
PASSWORD_HASH_ITERATIONS = 310_000
MAX_MUSIC_SIZE = 20 * 1024 * 1024
MAX_MUSIC_TRACKS = 12
MUSIC_FORMATS = {
    ".mp3": ("audio/mpeg", "MP3"),
    ".wav": ("audio/wav", "WAV"),
    ".ogg": ("audio/ogg", "OGG"),
    ".webm": ("audio/webm", "WEBM"),
    ".m4a": ("audio/mp4", "M4A"),
    ".mp4": ("audio/mp4", "MP4"),
    ".aac": ("audio/aac", "AAC"),
    ".opus": ("audio/ogg", "OPUS"),
    ".flac": ("audio/flac", "FLAC"),
}


WELCOME_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Welcome</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: "Segoe UI", sans-serif;
      background: #050916;
      color: #eef4ff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      overflow-x: hidden;
      background:
        radial-gradient(circle at 18% 20%, rgba(83, 137, 211, .24), transparent 24rem),
        radial-gradient(circle at 82% 70%, rgba(142, 93, 211, .18), transparent 28rem),
        linear-gradient(145deg, #080e20, #040713 65%, #080817);
    }
    body:before {
      content: "";
      position: fixed;
      inset: 0;
      pointer-events: none;
      opacity: .4;
      background-image:
        radial-gradient(circle, #fff 0 1px, transparent 1.5px),
        radial-gradient(circle, #9ec5ff 0 1px, transparent 1.5px);
      background-size: 91px 91px, 137px 137px;
      background-position: 12px 18px, 47px 61px;
    }
    .welcome {
      position: relative;
      z-index: 1;
      width: min(1120px, calc(100% - 32px));
      min-height: 100vh;
      margin: auto;
      display: grid;
      place-items: center;
      padding: 38px 0;
    }
    .hero {
      width: 100%;
      text-align: center;
    }
    .space-decor {
      position: fixed;
      inset: 0;
      z-index: 2;
      pointer-events: none;
    }
    .space-planet {
      position: absolute;
      border-radius: 50%;
      box-shadow: inset -8px -5px 12px rgba(0, 0, 0, .38), 0 0 24px rgba(151, 193, 255, .16);
      animation: floatPlanet 7s ease-in-out infinite;
    }
    .planet-mercury {
      left: 5%; top: 18%; width: 24px; height: 24px;
      background: radial-gradient(circle at 35% 30%, #ddd3bd, #8d806b 58%, #4d4850);
    }
    .planet-earth {
      right: 7%; top: 16%; width: 54px; height: 54px;
      background:
        radial-gradient(ellipse at 32% 38%, #80c59b 0 8%, transparent 9%),
        radial-gradient(circle at 38% 30%, #83c9ed 0 30%, #2877a8 62%, #15365f);
      animation-delay: -2s;
    }
    .planet-saturn {
      left: 4%; bottom: 17%; width: 62px; height: 62px;
      background: radial-gradient(circle at 38% 30%, #f1d18a, #b08a52 68%, #70583c);
      animation-delay: -4s;
    }
    .planet-saturn:after {
      content: "";
      position: absolute;
      left: -19px;
      top: 22px;
      width: 96px;
      height: 18px;
      border: 5px solid rgba(226, 207, 155, .78);
      border-radius: 50%;
      transform: rotate(-14deg);
    }
    .planet-mars {
      right: 5%; bottom: 18%; width: 31px; height: 31px;
      background: radial-gradient(circle at 35% 30%, #f29b72, #b64e38 62%, #612b29);
      animation-delay: -1s;
    }
    .satellite {
      position: absolute;
      width: 45px;
      height: 18px;
      filter: drop-shadow(0 5px 8px rgba(0, 0, 0, .5));
      animation: satelliteFloat 8s ease-in-out infinite;
    }
    .satellite:before {
      content: "";
      position: absolute;
      left: 16px;
      width: 13px;
      height: 18px;
      border: 1px solid #a9bdd3;
      background: #b9c7d3;
    }
    .satellite:after {
      content: "";
      position: absolute;
      left: -2px;
      top: 4px;
      width: 49px;
      height: 9px;
      background:
        linear-gradient(90deg, #4f85b5 0 21%, #2a5585 22% 24%, #4f85b5 25% 46%, transparent 47% 53%, #4f85b5 54% 75%, #2a5585 76% 78%, #4f85b5 79%);
      border: 1px solid #78a3c7;
    }
    .satellite-one { left: 16%; top: 11%; transform: rotate(-12deg); }
    .satellite-two { right: 3%; top: 50%; transform: rotate(18deg); animation-delay: -3s; }
    .zodiac-ring {
      position: absolute;
      inset: 0;
    }
    .zodiac {
      position: absolute;
      width: 102px;
      height: 76px;
      padding: 4px;
      border: 0;
      background: transparent;
      color: #dceaff;
      cursor: pointer;
      pointer-events: auto;
      filter: drop-shadow(0 2px 5px #000);
      animation: zodiacBob 5.8s ease-in-out infinite;
    }
    .zodiac svg { display: block; width: 100%; height: 52px; overflow: visible; }
    .zodiac polyline, .zodiac line {
      fill: none;
      stroke: #8eb6e8;
      stroke-width: 1.4;
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: .8;
    }
    .zodiac circle {
      fill: #e5f1ff;
      stroke: #a4c7f5;
      stroke-width: 1;
    }
    .zodiac-name {
      position: absolute;
      left: 50%;
      top: 70px;
      display: none;
      width: max-content;
      max-width: 140px;
      padding: 5px 9px;
      border: 1px solid #526b8e;
      border-radius: 12px;
      background: rgba(8, 16, 33, .95);
      color: #eff6ff;
      font-size: 11px;
      font-weight: 650;
      letter-spacing: .04em;
      text-align: center;
      transform: translateX(-50%);
    }
    .zodiac[aria-expanded="true"] .zodiac-name { display: block; }
    .zodiac:hover polyline, .zodiac:hover line,
    .zodiac[aria-expanded="true"] polyline, .zodiac[aria-expanded="true"] line {
      stroke: #c8e3ff;
      stroke-width: 2;
      opacity: 1;
    }
    .zodiac:focus-visible { outline: 2px solid #89c8ff; outline-offset: 3px; border-radius: 10px; }
    .zodiac-n1 { left: 3%; top: 5%; animation-delay: -.2s; }
    .zodiac-n2 { right: 17%; top: 5%; animation-delay: -2.5s; }
    .zodiac-n3 { left: 2%; top: 36%; animation-delay: -1.1s; }
    .zodiac-n4 { right: 2%; top: 36%; animation-delay: -3.4s; }
    .zodiac-n5 { left: 10%; bottom: 5%; animation-delay: -1.8s; }
    .zodiac-n6 { right: 10%; bottom: 5%; animation-delay: -4.4s; }
    .zodiac-n7 { left: 2%; top: 61%; animation-delay: -2.2s; }
    .zodiac-n8 { right: 2%; top: 61%; animation-delay: -5s; }
    .zodiac-n9 { left: 35%; top: 1%; animation-delay: -.9s; }
    .zodiac-n10 { right: 35%; top: 1%; animation-delay: -3s; }
    .zodiac-n11 { left: 27%; bottom: 2%; animation-delay: -1.5s; }
    .zodiac-n12 { right: 27%; bottom: 2%; animation-delay: -4s; }
    @keyframes floatPlanet {
      0%, 100% { transform: translateY(0) rotate(-2deg); }
      50% { transform: translateY(-12px) rotate(3deg); }
    }
    @keyframes satelliteFloat {
      0%, 100% { translate: 0 0; }
      50% { translate: 8px -9px; }
    }
    @keyframes zodiacBob {
      0%, 100% { transform: translateY(0); }
      50% { transform: translateY(-9px); }
    }
    @media (prefers-reduced-motion: reduce) {
      .zodiac { animation: none; }
    }
    .eyebrow {
      display: inline-block;
      margin-bottom: 14px;
      color: #82caf5;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: .18em;
      text-transform: uppercase;
    }
    h1 {
      margin: 0;
      font-size: clamp(38px, 7vw, 82px);
      line-height: 1.02;
      letter-spacing: -.045em;
      background: linear-gradient(90deg, #ffffff 10%, #91cfff 52%, #c4a4ff 90%);
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
    }
    .subtitle {
      max-width: 680px;
      margin: 18px auto 34px;
      color: #b7c5dc;
      font-size: clamp(15px, 2vw, 19px);
      line-height: 1.7;
    }
    .projects {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 12px;
    }
    .project {
      min-height: 170px;
      padding: 22px 16px;
      border: 1px solid #263957;
      border-radius: 16px;
      background: linear-gradient(145deg, rgba(21, 34, 59, .92), rgba(10, 17, 32, .92));
      color: #edf4ff;
      text-decoration: none;
      box-shadow: 0 18px 50px rgba(0, 0, 0, .22);
      transition: transform .18s, border-color .18s, background .18s;
    }
    .project:hover {
      transform: translateY(-6px);
      border-color: #70aee0;
      background: linear-gradient(145deg, rgba(31, 52, 86, .96), rgba(14, 22, 43, .96));
    }
    .project-icon {
      display: grid;
      width: 52px;
      height: 52px;
      margin: 0 auto 14px;
      place-items: center;
      border: 1px solid #3a5476;
      border-radius: 50%;
      background: #0e1a2e;
      font-size: 24px;
    }
    .project strong {
      display: block;
      margin-bottom: 7px;
      font-size: 16px;
    }
    .project span {
      color: #9dadc7;
      font-size: 12px;
      line-height: 1.5;
    }
    #ambient-sound {
      position: fixed;
      right: 18px;
      bottom: 18px;
      z-index: 10;
      width: 48px;
      height: 48px;
      padding: 0;
      border: 1px solid #526b8e;
      border-radius: 50%;
      background: #17243a;
      color: #fff;
      box-shadow: 0 8px 24px #0008;
      font-size: 22px;
      cursor: pointer;
    }
    @media (max-width: 820px) {
      .projects { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 480px) {
      .welcome { width: min(100% - 24px, 1120px); }
      .projects { grid-template-columns: 1fr; }
      .project { min-height: 125px; }
      .zodiac { width: 68px; height: 58px; padding: 2px; opacity: .8; }
      .zodiac svg { height: 42px; }
      .zodiac-name { top: 44px; font-size: 10px; }
      .space-planet { opacity: .72; transform: scale(.72); }
      .satellite { opacity: .65; }
    }
  </style>
</head>
<body>
  <div class="space-decor">
    <span class="space-planet planet-mercury" aria-hidden="true"></span>
    <span class="space-planet planet-earth" aria-hidden="true"></span>
    <span class="space-planet planet-saturn" aria-hidden="true"></span>
    <span class="space-planet planet-mars" aria-hidden="true"></span>
    <span class="satellite satellite-one" aria-hidden="true"></span>
    <span class="satellite satellite-two" aria-hidden="true"></span>
    <div class="zodiac-ring">
      <button class="zodiac zodiac-n1" type="button" aria-label="Tampilkan nama Aries" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="12,38 34,18 58,30 83,12"/><circle cx="12" cy="38" r="2.5"/><circle cx="34" cy="18" r="2.5"/><circle cx="58" cy="30" r="2.5"/><circle cx="83" cy="12" r="2.5"/></svg><span class="zodiac-name">Aries</span>
      </button>
      <button class="zodiac zodiac-n2" type="button" aria-label="Tampilkan nama Taurus" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="16,10 38,25 61,18 82,8"/><polyline points="38,25 54,44 72,40"/><circle cx="16" cy="10" r="2.5"/><circle cx="38" cy="25" r="2.5"/><circle cx="61" cy="18" r="2.5"/><circle cx="82" cy="8" r="2.5"/><circle cx="54" cy="44" r="2.5"/><circle cx="72" cy="40" r="2.5"/></svg><span class="zodiac-name">Taurus</span>
      </button>
      <button class="zodiac zodiac-n3" type="button" aria-label="Tampilkan nama Gemini" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="28,8 32,24 26,43"/><polyline points="68,8 64,24 70,43"/><line x1="32" y1="24" x2="64" y2="24"/><circle cx="28" cy="8" r="2.5"/><circle cx="32" cy="24" r="2.5"/><circle cx="26" cy="43" r="2.5"/><circle cx="68" cy="8" r="2.5"/><circle cx="64" cy="24" r="2.5"/><circle cx="70" cy="43" r="2.5"/></svg><span class="zodiac-name">Gemini</span>
      </button>
      <button class="zodiac zodiac-n4" type="button" aria-label="Tampilkan nama Cancer" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="18,12 40,22 58,39 82,30"/><polyline points="40,22 64,12"/><circle cx="18" cy="12" r="2.5"/><circle cx="40" cy="22" r="2.5"/><circle cx="58" cy="39" r="2.5"/><circle cx="82" cy="30" r="2.5"/><circle cx="64" cy="12" r="2.5"/></svg><span class="zodiac-name">Cancer</span>
      </button>
      <button class="zodiac zodiac-n5" type="button" aria-label="Tampilkan nama Leo" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="14,32 32,16 50,22 62,10 79,16 68,29 53,31 43,43"/><circle cx="14" cy="32" r="2.5"/><circle cx="32" cy="16" r="2.5"/><circle cx="50" cy="22" r="2.5"/><circle cx="62" cy="10" r="2.5"/><circle cx="79" cy="16" r="2.5"/><circle cx="68" cy="29" r="2.5"/><circle cx="53" cy="31" r="2.5"/><circle cx="43" cy="43" r="2.5"/></svg><span class="zodiac-name">Leo</span>
      </button>
      <button class="zodiac zodiac-n6" type="button" aria-label="Tampilkan nama Virgo" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="12,38 28,25 40,12 53,25 68,13 84,22"/><polyline points="53,25 60,43 78,39"/><circle cx="12" cy="38" r="2.5"/><circle cx="28" cy="25" r="2.5"/><circle cx="40" cy="12" r="2.5"/><circle cx="53" cy="25" r="2.5"/><circle cx="68" cy="13" r="2.5"/><circle cx="84" cy="22" r="2.5"/><circle cx="60" cy="43" r="2.5"/><circle cx="78" cy="39" r="2.5"/></svg><span class="zodiac-name">Virgo</span>
      </button>
      <button class="zodiac zodiac-n7" type="button" aria-label="Tampilkan nama Libra" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="20,14 50,9 78,18 70,39 42,44 20,14"/><line x1="20" y1="14" x2="70" y2="39"/><circle cx="20" cy="14" r="2.5"/><circle cx="50" cy="9" r="2.5"/><circle cx="78" cy="18" r="2.5"/><circle cx="70" cy="39" r="2.5"/><circle cx="42" cy="44" r="2.5"/></svg><span class="zodiac-name">Libra</span>
      </button>
      <button class="zodiac zodiac-n8" type="button" aria-label="Tampilkan nama Scorpio" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="12,12 26,22 39,31 52,25 65,34 78,27 86,16"/><polyline points="78,27 86,16 84,31"/><circle cx="12" cy="12" r="2.5"/><circle cx="26" cy="22" r="2.5"/><circle cx="39" cy="31" r="2.5"/><circle cx="52" cy="25" r="2.5"/><circle cx="65" cy="34" r="2.5"/><circle cx="78" cy="27" r="2.5"/><circle cx="86" cy="16" r="2.5"/></svg><span class="zodiac-name">Scorpio</span>
      </button>
      <button class="zodiac zodiac-n9" type="button" aria-label="Tampilkan nama Sagittarius" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="22,37 38,23 57,27 72,12 80,28 62,44 57,27"/><polyline points="72,12 88,10 80,28"/><circle cx="22" cy="37" r="2.5"/><circle cx="38" cy="23" r="2.5"/><circle cx="57" cy="27" r="2.5"/><circle cx="72" cy="12" r="2.5"/><circle cx="80" cy="28" r="2.5"/><circle cx="62" cy="44" r="2.5"/><circle cx="88" cy="10" r="2.5"/></svg><span class="zodiac-name">Sagittarius</span>
      </button>
      <button class="zodiac zodiac-n10" type="button" aria-label="Tampilkan nama Capricornus" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="12,18 29,34 45,23 61,40 78,29 88,12"/><polyline points="45,23 51,9 61,40"/><circle cx="12" cy="18" r="2.5"/><circle cx="29" cy="34" r="2.5"/><circle cx="45" cy="23" r="2.5"/><circle cx="61" cy="40" r="2.5"/><circle cx="78" cy="29" r="2.5"/><circle cx="88" cy="12" r="2.5"/><circle cx="51" cy="9" r="2.5"/></svg><span class="zodiac-name">Capricornus</span>
      </button>
      <button class="zodiac zodiac-n11" type="button" aria-label="Tampilkan nama Aquarius" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="12,17 27,11 40,20 55,13 69,22 85,14"/><polyline points="20,38 36,31 50,40 66,32 82,41"/><line x1="40" y1="20" x2="36" y2="31"/><circle cx="12" cy="17" r="2.5"/><circle cx="27" cy="11" r="2.5"/><circle cx="40" cy="20" r="2.5"/><circle cx="55" cy="13" r="2.5"/><circle cx="69" cy="22" r="2.5"/><circle cx="85" cy="14" r="2.5"/><circle cx="20" cy="38" r="2.5"/><circle cx="36" cy="31" r="2.5"/><circle cx="50" cy="40" r="2.5"/><circle cx="66" cy="32" r="2.5"/><circle cx="82" cy="41" r="2.5"/></svg><span class="zodiac-name">Aquarius</span>
      </button>
      <button class="zodiac zodiac-n12" type="button" aria-label="Tampilkan nama Pisces" aria-expanded="false">
        <svg viewBox="0 0 100 55" aria-hidden="true"><polyline points="15,15 30,26 17,40"/><polyline points="85,15 70,26 83,40"/><line x1="30" y1="26" x2="70" y2="26"/><circle cx="15" cy="15" r="2.5"/><circle cx="30" cy="26" r="2.5"/><circle cx="17" cy="40" r="2.5"/><circle cx="85" cy="15" r="2.5"/><circle cx="70" cy="26" r="2.5"/><circle cx="83" cy="40" r="2.5"/></svg><span class="zodiac-name">Pisces</span>
      </button>
    </div>
  </div>
  <main class="welcome">
    <section class="hero">
      <div class="eyebrow">Astronomy Project</div>
      <h1>Welcome</h1>
      <p class="subtitle">Pilih petualanganmu untuk menjelajahi Tata Surya, mempelajari astronomi, atau merakit satelit.</p>
      <div class="projects">
        <a class="project" href="/solar"><span class="project-icon">🪐</span><strong>Solar System</strong><span>Simulasikan orbit delapan planet</span></a>
        <a class="project" href="/game"><span class="project-icon">🚀</span><strong>Cosmic Quest</strong><span>Eksplorasi misi dan quiz luar angkasa</span></a>
        <a class="project" href="/galaxy-strike"><span class="project-icon">👾</span><strong>Galaxy Strike</strong><span>Terbang dan lawan armada alien</span></a>
        <a class="project" href="/learn"><span class="project-icon">📘</span><strong>Panduan Astronomi</strong><span>Baca penjelasan dan contoh astronomi</span></a>
        <a class="project" href="/lessons"><span class="project-icon">🔭</span><strong>Pelajaran Astronomi</strong><span>Jelajahi 12 tema utama astronomi</span></a>
        <a class="project" href="/satellite"><span class="project-icon">🛰️</span><strong>Rakit Satelit</strong><span>Susun komponen dalam misi interaktif</span></a>
      </div>
    </section>

  </main>
  <button type="button" id="ambient-sound" aria-label="Aktifkan backsound" title="Aktifkan backsound">🔇</button>
  <script>
    let context=null,gain=null,playing=false;
    function createSound(){
      context=new(window.AudioContext||window.webkitAudioContext)();
      gain=context.createGain();gain.gain.value=0;
      const filter=context.createBiquadFilter();filter.type="lowpass";filter.frequency.value=820;
      gain.connect(filter);filter.connect(context.destination);
      const echo=context.createDelay(2),feedback=context.createGain(),echoGain=context.createGain();
      echo.delayTime.value=.75;feedback.gain.value=.2;echoGain.gain.value=.18;
      filter.connect(echo);echo.connect(feedback);feedback.connect(echo);echo.connect(echoGain);echoGain.connect(context.destination);
      [55,82.41,110,164.81,220].forEach((frequency,index)=>{
        const oscillator=context.createOscillator(),voiceGain=context.createGain();
        oscillator.type=index===0||index===2?"sine":"triangle";
        oscillator.frequency.value=frequency;
        oscillator.detune.value=[-3,4,0,-4,3][index];voiceGain.gain.value=index===0?.34:.22;
        oscillator.connect(voiceGain);voiceGain.connect(gain);oscillator.start();
      });
      const lfo=context.createOscillator(),lfoGain=context.createGain();
      lfo.frequency.value=.08;lfoGain.gain.value=130;
      lfo.connect(lfoGain);lfoGain.connect(filter.frequency);lfo.start();
    }
    document.getElementById("ambient-sound").addEventListener("click",async event=>{
      if(!context)createSound();
      await context.resume();
      playing=!playing;
      const now=context.currentTime;
      gain.gain.cancelScheduledValues(now);gain.gain.setValueAtTime(gain.gain.value,now);
      gain.gain.linearRampToValueAtTime(playing?.18:0,now+.8);
      event.target.textContent=playing?"🔊":"🔇";
      event.target.setAttribute("aria-label",playing?"Nonaktifkan backsound":"Aktifkan backsound");
      event.target.title=playing?"Nonaktifkan backsound":"Aktifkan backsound";
    });
    document.querySelectorAll(".zodiac").forEach(button=>{
      button.addEventListener("click",()=>{
        const expanded=button.getAttribute("aria-expanded")==="true";
        document.querySelectorAll(".zodiac").forEach(item=>item.setAttribute("aria-expanded","false"));
        button.setAttribute("aria-expanded",String(!expanded));
        button.setAttribute("aria-label",`${expanded?"Tampilkan":"Sembunyikan"} nama ${button.querySelector(".zodiac-name").textContent}`);
      });
    });
  </script>
</body>
</html>
"""

PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Solar System Orbit Visualizer</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: "Segoe UI", sans-serif;
      background: #070b16;
      color: #e8eefb;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      background:
        radial-gradient(ellipse at 48% 42%, #14213b 0, #090f20 42%, #070b16 78%);
    }

    .app {
      width: min(1200px, 100%);
      min-height: 100vh;
      margin: 0 auto;
      padding: 24px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    header {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 16px;
    }

    h1 { margin: 0; font-size: clamp(24px, 4vw, 36px); letter-spacing: .02em; }
    .subtitle, .note { color: #9aa9c5; }
    .subtitle { margin: 6px 0 0; }
    .header-actions { display: flex; align-items: center; gap: 18px; }
    .nav-link { color: #9fcaff; text-decoration: none; }
    .nav-link:hover { color: #e8eefb; text-decoration: underline; }

    .toolbar, .control-group {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }

    .toolbar {
      padding: 12px 14px;
      border: 1px solid #26334c;
      border-radius: 12px;
      background: #111a2bdb;
    }

    button {
      border: 1px solid #344463;
      border-radius: 8px;
      padding: 8px 12px;
      background: #1a2840;
      color: #e8eefb;
      font: inherit;
      cursor: pointer;
    }

    button:hover { background: #263a5b; }
    button:focus-visible, input:focus-visible { outline: 2px solid #79b8ff; outline-offset: 2px; }
    label { color: #bfcae0; font-size: 14px; }
    input[type="range"] { width: 110px; accent-color: #7ab8ff; vertical-align: middle; }
    output { display: inline-block; min-width: 38px; color: #9fcaff; }

    .stage {
      flex: 1;
      min-height: 440px;
      display: grid;
      grid-template-columns: minmax(0, 1fr) 220px;
      overflow: hidden;
      border: 1px solid #26334c;
      border-radius: 14px;
      background: #070d1b99;
    }

    canvas { display: block; width: 100%; height: 100%; min-height: 440px; }

    aside {
      padding: 18px 14px;
      border-left: 1px solid #26334c;
      background: #0c1424d9;
    }

    h2 { margin: 0 0 14px; font-size: 15px; font-weight: 600; }
    #planet-list { display: grid; gap: 7px; }
    .planet-item {
      width: 100%;
      display: grid;
      grid-template-columns: 12px 1fr;
      gap: 9px;
      align-items: center;
      text-align: left;
      padding: 8px;
      background: transparent;
      border-color: transparent;
    }

    .planet-item[aria-pressed="false"] { opacity: .42; }
    .planet-dot { width: 10px; height: 10px; border-radius: 50%; }
    .planet-name { display: block; font-size: 13px; }
    .planet-data { display: block; margin-top: 2px; color: #8e9bb4; font-size: 11px; }
    .note { margin: 14px 0 0; font-size: 12px; line-height: 1.5; }
    .planet-facts { padding: 20px; border: 1px solid #26334c; border-radius: 14px; background: #0c1424d9; }
    .planet-facts > p { margin: 0 0 16px; color: #9aa9c5; line-height: 1.6; }
    .planet-facts-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
    .planet-fact-card { min-width: 0; padding: 14px; border: 1px solid #263957; border-radius: 12px; background: #101b2f; }
    .planet-fact-card h3 { margin: 0 0 10px; font-size: 15px; }
    .planet-fact-card dl { display: grid; gap: 8px; margin: 0; }
    .planet-fact-card dl div { display: grid; gap: 2px; }
    .planet-fact-card dt { color: #8e9bb4; font-size: 11px; }
    .planet-fact-card dd { margin: 0; color: #dce6f8; font-size: 13px; line-height: 1.45; }
    .planet-spin-direction { margin: 10px 0 0; color: #9fcaff; font-size: 11px; line-height: 1.45; }
    .orbit-explanation { margin-top: 16px; padding: 16px; border: 1px solid #344463; border-radius: 12px; background: #111a2b; }
    .orbit-explanation h3 { margin: 0 0 8px; font-size: 16px; }
    .orbit-explanation p, .orbit-explanation li { color: #c3cee0; line-height: 1.65; }
    .orbit-explanation p { margin: 0 0 12px; }
    .orbit-explanation ol { margin: 0; padding-left: 22px; }
    .orbit-explanation li + li { margin-top: 6px; }
    footer { display: flex; justify-content: space-between; gap: 12px; font-size: 12px; }

    @media (max-width: 720px) {
      .app { padding: 16px; }
      header { align-items: flex-start; flex-direction: column; }
      .stage { grid-template-columns: 1fr; }
      canvas { min-height: 360px; }
      aside { border-left: 0; border-top: 1px solid #26334c; }
      #planet-list { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .planet-facts-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      footer { flex-direction: column; }
    }
    @media (max-width: 460px) {
      .planet-facts { padding: 14px; }
      .planet-facts-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main class="app">
    <header>
      <div>
        <h1>Solar System</h1>
        <p class="subtitle">Visualizer orbit delapan planet mengelilingi Matahari</p>
      </div>
      <div class="header-actions">
        <a class="nav-link" href="/game">COSMIC QUEST</a>
        <a class="nav-link" href="/satellite">Game rakit satelit</a>
        <a class="nav-link" href="/learn">Panduan astronomi</a>
        <a class="nav-link" href="/lessons">Pelajaran astronomi</a>
        <div id="sim-time" aria-live="polite">Waktu simulasi: 0.00 tahun</div>
      </div>
    </header>

    <section class="toolbar" aria-label="Kontrol simulasi">
      <div class="control-group">
        <button id="pause" type="button">Jeda</button>
        <button id="reset" type="button">Ulangi</button>
      </div>
      <div class="control-group">
        <label for="speed">Kecepatan</label>
        <input id="speed" type="range" min="0.2" max="5" step="0.1" value="1">
        <output id="speed-value" for="speed">1.0x</output>
      </div>
      <div class="control-group">
        <label for="zoom">Zoom</label>
        <input id="zoom" type="range" min="0.7" max="12" step="0.1" value="1">
        <output id="zoom-value" for="zoom">1.0x</output>
      </div>
      <div class="control-group">
        <label><input id="trails" type="checkbox" checked> Jejak orbit</label>
        <label><input id="labels" type="checkbox" checked> Nama planet</label>
      </div>
    </section>

    <section class="stage" aria-label="Animasi tata surya">
      <canvas id="space" aria-label="Animasi orbit planet"></canvas>
      <aside>
        <h2>Planet (klik untuk tampil/sembunyi)</h2>
        <div id="planet-list"></div>
        <p class="note">Jarak rata-rata dari Matahari dalam AU. Orbit dan ukuran planet disederhanakan agar mudah dilihat.</p>
        <p class="note"><strong>Hukum Kepler:</strong><br>1. Orbit berbentuk elips dengan Matahari di satu fokus.<br>2. Planet menyapu luas sama dalam waktu sama.<br>3. T² sebanding dengan a³.</p>
      </aside>
    </section>

    <section class="planet-facts" aria-labelledby="planet-facts-title">
      <h2 id="planet-facts-title">Rotasi dan orbit planet</h2>
      <p>Rotasi adalah putaran planet pada porosnya; orbit (revolusi) adalah perjalanan planet mengelilingi Matahari. Angka berikut merupakan perkiraan.</p>
      <div id="planet-facts-list" class="planet-facts-grid"></div>
      <article class="orbit-explanation">
        <h3>Mengapa planet berputar?</h3>
        <p>Planet terbentuk dari piringan gas dan debu yang sudah bergerak. Saat materi berkumpul, kekekalan momentum sudut mempertahankan putaran itu. Tumbukan dan gaya pasang surut kemudian mengubah kecepatan atau kemiringan putarannya. Hukum Kepler tidak menyebabkan rotasi poros; hukum itu menjelaskan gerak orbit planet mengelilingi Matahari.</p>
        <h3>Tiga hukum Kepler untuk orbit</h3>
        <ol>
          <li><strong>Hukum I:</strong> orbit planet berbentuk elips, dengan Matahari berada di salah satu fokus.</li>
          <li><strong>Hukum II:</strong> garis penghubung planet–Matahari menyapu luas yang sama dalam waktu yang sama; planet bergerak lebih cepat saat lebih dekat ke Matahari.</li>
          <li><strong>Hukum III:</strong> kuadrat periode orbit sebanding dengan pangkat tiga sumbu semi-mayor (<strong>T² ∝ a³</strong>). Karena itu, planet yang lebih jauh umumnya memerlukan waktu lebih lama untuk mengorbit Matahari.</li>
        </ol>
      </article>
    </section>

    <footer>
      <span>Model orbit melingkar dengan periode orbit pendekatan.</span>
      <span>Tekan Ctrl+C di terminal untuk menutup visualizer.</span>
      <span>By AlifFirstzy</span>
    </footer>
  </main>
  <script>
    const planets = [
      { name: "Merkurius", distance: 0.387, period: 0.241, rotation: "58,6 hari Bumi", orbitPeriod: "87,97 hari Bumi", direction: "Searah rotasi mayoritas planet", color: "#b9a58b", size: 3, phase: -1.1 },
      { name: "Venus", distance: 0.723, period: 0.615, rotation: "243 hari Bumi", orbitPeriod: "224,7 hari Bumi", direction: "Retrograde: berlawanan arah rotasi mayoritas planet", color: "#f2c078", size: 5, phase: 1.8 },
      { name: "Bumi", distance: 1, period: 1, rotation: "23 jam 56 menit", orbitPeriod: "365,26 hari Bumi", direction: "Searah rotasi mayoritas planet", color: "#55a8ff", size: 5, phase: 0.4 },
      { name: "Mars", distance: 1.524, period: 1.881, rotation: "24 jam 37 menit", orbitPeriod: "686,98 hari Bumi", direction: "Searah rotasi mayoritas planet", color: "#f07852", size: 4, phase: 2.4 },
      { name: "Jupiter", distance: 5.203, period: 11.86, rotation: "9 jam 56 menit", orbitPeriod: "11,86 tahun Bumi", direction: "Searah rotasi mayoritas planet", color: "#e5bd91", size: 9, phase: -2.2 },
      { name: "Saturnus", distance: 9.537, period: 29.46, rotation: "Sekitar 10 jam 33 menit", orbitPeriod: "29,46 tahun Bumi", direction: "Searah rotasi mayoritas planet", color: "#e7d19a", size: 8, phase: 0.9 },
      { name: "Uranus", distance: 19.191, period: 84.01, rotation: "Sekitar 17 jam 14 menit", orbitPeriod: "84,01 tahun Bumi", direction: "Retrograde; sumbu rotasinya miring sekitar 98°", color: "#85d9dc", size: 7, phase: -0.5 },
      { name: "Neptunus", distance: 30.07, period: 164.8, rotation: "Sekitar 16 jam 6 menit", orbitPeriod: "164,8 tahun Bumi", direction: "Searah rotasi mayoritas planet", color: "#668cff", size: 7, phase: 2.9 }
    ];

    const canvas = document.getElementById("space");
    const ctx = canvas.getContext("2d");
    const speed = document.getElementById("speed");
    const zoom = document.getElementById("zoom");
    const trailsToggle = document.getElementById("trails");
    const labelsToggle = document.getElementById("labels");
    const pauseButton = document.getElementById("pause");
    const simTime = document.getElementById("sim-time");
    let width = 0;
    let height = 0;
    let stars = [];
    let paused = false;
    let simulationYears = 0;
    let previousFrame = 0;
    let lastTimeUpdate = 0;

    function resizeCanvas() {
      const bounds = canvas.getBoundingClientRect();
      const pixelRatio = window.devicePixelRatio || 1;
      width = bounds.width;
      height = bounds.height;
      canvas.width = Math.round(width * pixelRatio);
      canvas.height = Math.round(height * pixelRatio);
      ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
      stars = Array.from({ length: 150 }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        radius: Math.random() * 1.3 + 0.2,
        alpha: Math.random() * 0.65 + 0.2
      }));
    }

    function buildPlanetList() {
      const list = document.getElementById("planet-list");
      for (const planet of planets) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "planet-item";
        button.setAttribute("aria-pressed", "true");
        button.setAttribute("aria-label", `Sembunyikan ${planet.name}`);
        button.innerHTML =
          `<span class="planet-dot" style="background:${planet.color}"></span>` +
          `<span><span class="planet-name">${planet.name}</span>` +
          `<span class="planet-data">${planet.distance} AU · ${planet.period} th</span></span>`;
        button.addEventListener("click", () => {
          const visible = button.getAttribute("aria-pressed") !== "true";
          button.setAttribute("aria-pressed", String(visible));
          button.setAttribute("aria-label", `${visible ? "Sembunyikan" : "Tampilkan"} ${planet.name}`);
          planet.visible = visible;
        });
        planet.visible = true;
        list.appendChild(button);
      }
    }

    function buildPlanetExplanations() {
      const list = document.getElementById("planet-facts-list");
      for (const planet of planets) {
        const card = document.createElement("article");
        card.className = "planet-fact-card";
        card.innerHTML =
          `<h3><span class="planet-dot" style="display:inline-block;background:${planet.color};margin-right:8px"></span>${planet.name}</h3>` +
          `<dl><div><dt>Rotasi pada poros</dt><dd>${planet.rotation}</dd></div>` +
          `<div><dt>Satu orbit mengelilingi Matahari</dt><dd>${planet.orbitPeriod}</dd></div></dl>` +
          `<p class="planet-spin-direction">${planet.direction}</p>`;
        list.appendChild(card);
      }
    }

    function draw(now) {
      const elapsed = previousFrame ? Math.min((now - previousFrame) / 1000, 0.1) : 0;
      previousFrame = now;
      if (!paused) simulationYears += elapsed * Number(speed.value) * 0.2;

      ctx.clearRect(0, 0, width, height);
      ctx.fillStyle = "#050b18";
      ctx.fillRect(0, 0, width, height);

      for (const star of stars) {
        ctx.beginPath();
        ctx.fillStyle = `rgba(210,225,255,${star.alpha})`;
        ctx.arc(star.x, star.y, star.radius, 0, Math.PI * 2);
        ctx.fill();
      }

      const centerX = width / 2;
      const centerY = height / 2;
      const zoomFactor = Number(zoom.value);
      const scale = Math.min(width, height) * 0.45 / 30.07 * zoomFactor;

      for (const planet of planets) {
        if (!planet.visible) continue;
        ctx.beginPath();
        ctx.strokeStyle = "rgba(151, 174, 215, 0.2)";
        ctx.lineWidth = 1;
        ctx.arc(centerX, centerY, planet.distance * scale, 0, Math.PI * 2);
        ctx.stroke();
      }

      const positions = planets.map(planet => {
        const angle = planet.phase + simulationYears * Math.PI * 2 / planet.period;
        return {
          x: centerX + Math.cos(angle) * planet.distance * scale,
          y: centerY + Math.sin(angle) * planet.distance * scale
        };
      });

      if (trailsToggle.checked) {
        planets.forEach((planet, index) => {
          if (!planet.visible) return;
          ctx.beginPath();
          ctx.strokeStyle = `${planet.color}66`;
          ctx.lineWidth = Math.max(1, 1.5 / Math.sqrt(zoomFactor));
          ctx.lineCap = "round";
          ctx.lineJoin = "round";
          const currentAngle = planet.phase + simulationYears * Math.PI * 2 / planet.period;
          const trailLength = Math.min(1.15, 0.55 + zoomFactor * 0.05);
          for (let step = 0; step <= 36; step++) {
            const angle = currentAngle - trailLength + trailLength * step / 36;
            const pointX = centerX + Math.cos(angle) * planet.distance * scale;
            const pointY = centerY + Math.sin(angle) * planet.distance * scale;
            if (step === 0) ctx.moveTo(pointX, pointY);
            else ctx.lineTo(pointX, pointY);
          }
          ctx.stroke();
          ctx.lineCap = "butt";
          ctx.lineJoin = "miter";
        });
      } else {
        for (const planet of planets) planet.trail = [];
      }

      const sunRadius = 8;
      const sunGlowRadius = 28;
      const sunGlow = ctx.createRadialGradient(centerX, centerY, 2, centerX, centerY, sunGlowRadius);
      sunGlow.addColorStop(0, "rgba(255, 202, 91, 0.45)");
      sunGlow.addColorStop(1, "rgba(255, 202, 91, 0)");
      ctx.fillStyle = sunGlow;
      ctx.beginPath();
      ctx.arc(centerX, centerY, sunGlowRadius, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#ffd166";
      ctx.beginPath();
      ctx.arc(centerX, centerY, sunRadius, 0, Math.PI * 2);
      ctx.fill();

      planets.forEach((planet, index) => {
        if (!planet.visible) return;
        const point = positions[index];
        ctx.fillStyle = planet.color;
        ctx.shadowColor = planet.color;
        ctx.shadowBlur = 12;
        ctx.beginPath();
        ctx.arc(point.x, point.y, planet.size, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;
        if (labelsToggle.checked) {
          ctx.font = "12px Segoe UI, sans-serif";
          ctx.fillStyle = "#dce6f8";
          ctx.fillText(planet.name, point.x + planet.size + 5, point.y - planet.size - 2);
        }
      });

      if (now - lastTimeUpdate > 250) {
        simTime.textContent = `Waktu simulasi: ${simulationYears.toFixed(2)} tahun`;
        lastTimeUpdate = now;
      }
      requestAnimationFrame(draw);
    }

    speed.addEventListener("input", () => {
      document.getElementById("speed-value").value = `${Number(speed.value).toFixed(1)}x`;
    });
    zoom.addEventListener("input", () => {
      document.getElementById("zoom-value").value = `${Number(zoom.value).toFixed(1)}x`;
      for (const planet of planets) planet.trail = [];
    });
    pauseButton.addEventListener("click", () => {
      paused = !paused;
      pauseButton.textContent = paused ? "Lanjutkan" : "Jeda";
      pauseButton.setAttribute("aria-pressed", String(paused));
    });
    document.getElementById("reset").addEventListener("click", () => {
      simulationYears = 0;
      for (const planet of planets) planet.trail = [];
    });

    buildPlanetList();
    buildPlanetExplanations();
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);
    requestAnimationFrame(draw);
    const ambientButton = document.createElement("button");
    ambientButton.type = "button";
    ambientButton.id = "ambient-sound";
    ambientButton.setAttribute("aria-label", "Aktifkan backsound");
    ambientButton.title = "Aktifkan backsound";
    ambientButton.textContent = "🔇";
    ambientButton.style.cssText = "position:fixed;right:18px;bottom:18px;z-index:1000;width:48px;height:48px;padding:0;border-radius:50%;font-size:22px;border:1px solid #526b8e;background:#17243a;color:#fff;box-shadow:0 8px 24px #0008;cursor:pointer;";
    document.body.appendChild(ambientButton);
    let ambientContext=null, ambientGain=null, ambientPlaying=false;
    function createAmbientSound() {
      ambientContext = new (window.AudioContext || window.webkitAudioContext)();
      ambientGain = ambientContext.createGain();
      ambientGain.gain.value = 0;
      const filter = ambientContext.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 820;
      ambientGain.connect(filter);
      filter.connect(ambientContext.destination);
      const echo = ambientContext.createDelay(2);
      const feedback = ambientContext.createGain();
      const echoGain = ambientContext.createGain();
      echo.delayTime.value = .75;
      feedback.gain.value = .2;
      echoGain.gain.value = .18;
      filter.connect(echo);
      echo.connect(feedback);
      feedback.connect(echo);
      echo.connect(echoGain);
      echoGain.connect(ambientContext.destination);
      [55,82.41,110,164.81,220].forEach((frequency,index)=>{
        const oscillator = ambientContext.createOscillator();
        const voiceGain = ambientContext.createGain();
        oscillator.type = index===0||index===2?"sine":"triangle";
        oscillator.frequency.value = frequency;
        oscillator.detune.value = [-3,4,0,-4,3][index];
        voiceGain.gain.value = index===0?.34:.22;
        oscillator.connect(voiceGain);
        voiceGain.connect(ambientGain);
        oscillator.start();
      });
      const lfo = ambientContext.createOscillator();
      const lfoGain = ambientContext.createGain();
      lfo.frequency.value = 0.08;
      lfoGain.gain.value = 130;
      lfo.connect(lfoGain);
      lfoGain.connect(filter.frequency);
      lfo.start();
    }
    ambientButton.addEventListener("click", async ()=>{
      if(!ambientContext) createAmbientSound();
      await ambientContext.resume();
      ambientPlaying=!ambientPlaying;
      const now=ambientContext.currentTime;
      ambientGain.gain.cancelScheduledValues(now);
      ambientGain.gain.setValueAtTime(ambientGain.gain.value,now);
      ambientGain.gain.linearRampToValueAtTime(ambientPlaying?.18:0,now+.8);
      ambientButton.textContent=ambientPlaying?"🔊":"🔇";
      ambientButton.setAttribute("aria-label",ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound");
      ambientButton.title=ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound";
      localStorage.setItem("astronomyAmbientEnabled",ambientPlaying?"true":"false");
    });
  </script>
</body>
</html>
"""

LEARN_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Panduan Astronomi</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: "Segoe UI", sans-serif;
      background: #070b16;
      color: #e8eefb;
      scroll-behavior: smooth;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background: radial-gradient(ellipse at 50% 0, #14213b 0, #090f20 42%, #070b16 78%);
    }

    a { color: #9fcaff; }
    a:hover { color: #e8eefb; }

    .app {
      width: min(1050px, 100%);
      margin: 0 auto;
      padding: 24px;
    }

    .topbar, .topnav, .hero-meta, .resource-links {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .topbar { margin-bottom: 32px; }
    .brand { color: #e8eefb; font-weight: 650; text-decoration: none; }
    .topnav { justify-content: flex-end; }
    .topnav a { text-decoration: none; }
    .topnav .active { color: #e8eefb; }

    .hero {
      padding: clamp(24px, 5vw, 48px);
      border: 1px solid #293956;
      border-radius: 18px;
      background: linear-gradient(120deg, #162440e8, #10192be8);
    }

    .eyebrow { color: #89baff; font-size: 13px; letter-spacing: .12em; text-transform: uppercase; }
    h1 { margin: 10px 0; font-size: clamp(32px, 6vw, 52px); }
    h2 { margin: 0 0 14px; font-size: clamp(21px, 3vw, 28px); }
    h3 { margin: 20px 0 8px; font-size: 17px; }
    p { line-height: 1.75; color: #c1cce0; }
    .hero p { max-width: 760px; margin-bottom: 0; }
    .toc {
      display: flex;
      flex-wrap: wrap;
      gap: 9px;
      margin: 18px 0 28px;
    }

    .toc a, .back-link {
      display: inline-block;
      padding: 8px 12px;
      border: 1px solid #2c3b57;
      border-radius: 999px;
      background: #101a2d;
      text-decoration: none;
      font-size: 13px;
    }
    section.topic {
      margin: 18px 0;
      padding: clamp(20px, 4vw, 30px);
      border: 1px solid #26334c;
      border-radius: 14px;
      background: #0e1728e8;
      scroll-margin-top: 18px;
    }

    .topic p:first-of-type { margin-top: 0; }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    .fact, .person {
      padding: 16px;
      border: 1px solid #263650;
      border-radius: 11px;
      background: #111d31;
    }

    .fact h3, .person h3 { margin-top: 0; }
    .formula {
      display: block;
      overflow-x: auto;
      margin: 12px 0;
      padding: 14px;
      border: 1px solid #304463;
      border-radius: 9px;
      background: #08111f;
      color: #b7d8ff;
      font: 15px Consolas, "Courier New", monospace;
    }

    pre {
      overflow-x: auto;
      margin: 14px 0 8px;
      padding: 18px;
      border: 1px solid #304463;
      border-radius: 10px;
      background: #070d18;
      color: #d3e2f7;
      font: 13px/1.65 Consolas, "Courier New", monospace;
      tab-size: 4;
    }

    .callout {
      margin-top: 14px;
      padding: 12px 15px;
      border-left: 3px solid #76b8ff;
      background: #13223a;
      color: #c1cce0;
      line-height: 1.7;
    }
    .person p, .fact p { margin-bottom: 0; }
    .years { color: #91a7c7; font-size: 13px; }
    .resource-links { flex-wrap: wrap; justify-content: flex-start; }
    .resource-links a { padding: 9px 12px; border: 1px solid #304463; border-radius: 8px; text-decoration: none; }
    footer { display: flex; justify-content: space-between; gap: 12px; margin: 24px 0 8px; color: #8e9bb4; font-size: 12px; }

    @media (max-width: 650px) {
      .app { padding: 16px; }
      .topbar { align-items: flex-start; flex-direction: column; margin-bottom: 22px; }
      .topnav { justify-content: flex-start; }
      .grid { grid-template-columns: 1fr; }
      footer { flex-direction: column; }
    }
  </style>
</head>
<body>
  <main class="app">
    <header class="topbar">
      <a class="brand" href="/solar">SOLAR SYSTEM</a>
      <nav class="topnav" aria-label="Navigasi utama">
        <a href="/solar">Visualizer orbit</a>
        <a class="active" href="/learn" aria-current="page">Panduan astronomi</a>
        <a href="/lessons">Pelajaran astronomi</a>
        <a href="/game">COSMIC QUEST</a>
        <a href="/satellite">Game rakit satelit</a>
      </nav>
    </header>

    <div class="hero">
      <div class="eyebrow">Belajar membaca langit</div>
      <h1>Panduan Astronomi</h1>
      <p>Kenali sistem koordinat langit, orbit, lubang hitam, arsip data astronomi, dan perbedaan astronomi dengan astrologi.</p>
    </div>

    <nav class="toc" aria-label="Daftar isi">
      <a href="#koordinat">Koordinat langit</a>
      <a href="#ekliptika">Ekliptika</a>
      <a href="#kepler">Kepler & gravitasi</a>
      <a href="#blackhole">Lubang hitam</a>
      <a href="#python">Python: orbit elips</a>
      <a href="#arsip">Arsip data</a>
      <a href="#zodiak">Zodiak</a>
      <a href="#ilmuwan">Ilmuwan</a>
    </nav>

    <section class="topic" id="koordinat">
      <div class="eyebrow">01 · Posisi benda langit</div>
      <h2>Right Ascension dan Declination</h2>
      <p>Astronom memakai sistem koordinat ekuatorial untuk menyatakan posisi di bola langit. Bayangkan garis lintang dan bujur pada Bumi, tetapi diproyeksikan ke langit.</p>
      <div class="grid">
        <article class="fact">
          <h3>Right Ascension (RA)</h3>
          <p>Asensio rekta adalah koordinat seperti bujur langit. Titik nolnya berada di titik ekuinoks vernal; nilainya bertambah ke arah timur dan biasanya ditulis dalam jam, menit, detik. Satu putaran 360° sama dengan 24 jam RA.</p>
        </article>
        <article class="fact">
          <h3>Declination (Dec)</h3>
          <p>Deklinasi adalah koordinat seperti lintang langit, diukur dari ekuator langit. Rentangnya −90° sampai +90°: nilai positif di utara ekuator langit dan negatif di selatan.</p>
        </article>
      </div>
      <div class="callout">RA/Dec bukan koordinat horizontal Altitude/Azimuth yang berubah mengikuti lokasi dan waktu pengamat. Katalog juga dapat menyebut epoch, misalnya J2000, karena kerangka langit berubah perlahan akibat presesi.</div>
      <div class="callout"><strong>Contoh:</strong> Nebula Orion berada kira-kira pada RA 5 jam 35 menit dan Dec −5° 23′. Angka ini membantu teleskop menunjuk ke arah objek; RA bukan jam setempat dan Dec bukan ketinggian objek di atas horizon.</div>
    </section>

    <section class="topic" id="ekliptika">
      <div class="eyebrow">02 · Jalur tampak Matahari</div>
      <h2>Apa itu lintasan ekliptika?</h2>
      <p>Ekliptika adalah garis pada bola langit yang dilalui Matahari sepanjang tahun jika dilihat dari Bumi. Secara geometri, garis itu merupakan proyeksi bidang orbit Bumi ke langit. Bidang ekuator langit miring sekitar 23,4° terhadap ekliptika.</p>
      <p>Planet-planet utama bergerak dekat bidang ekliptika, tetapi tidak tepat di atasnya: setiap orbit punya inklinasi sendiri. Bulan juga mengorbit dekat, tetapi bidang orbitnya miring beberapa derajat.</p>
      <div class="callout">Ekliptika adalah acuan astronomi untuk posisi di langit. Ia tidak menyatakan bahwa bintang-bintang di belakang Matahari berada pada jarak yang sama; rasi bintang hanya pola arah pandang dari Bumi.</div>
      <div class="callout"><strong>Contoh:</strong> Gerhana Matahari tidak terjadi setiap bulan baru. Orbit Bulan miring sekitar 5° terhadap ekliptika, sehingga Bulan biasanya melintas sedikit di atas atau di bawah Matahari; gerhana terjadi saat bulan baru dekat titik perpotongan kedua bidang orbit.</div>
    </section>

    <section class="topic" id="kepler">
      <div class="eyebrow">03 · Gerak dan gaya</div>
      <h2>Hukum Kepler dan gravitasi Newton</h2>
      <div class="grid">
        <article class="fact">
          <h3>Hukum I · Orbit elips</h3>
          <p>Orbit planet berbentuk elips, dengan Matahari berada di salah satu fokus, bukan di pusat elips. Lingkaran adalah kasus khusus elips dengan eksentrisitas nol.</p>
        </article>
        <article class="fact">
          <h3>Hukum II · Luas yang sama</h3>
          <p>Garis yang menghubungkan planet dan Matahari menyapu luas yang sama dalam selang waktu yang sama. Planet bergerak lebih cepat saat dekat Matahari (perihelion) dan lebih lambat saat jauh (aphelion).</p>
        </article>
        <article class="fact">
          <h3>Hukum III · Periode orbit</h3>
          <p>Untuk benda-benda yang mengorbit massa pusat yang sama, kuadrat periode orbit sebanding dengan pangkat tiga sumbu semi-mayor orbit.</p>
          <code class="formula">T² ∝ a³</code>
          <p>Untuk orbit planet mengelilingi Matahari, jika T dalam tahun dan a dalam AU, pendekatannya T² ≈ a³.</p>
        </article>
        <article class="fact">
          <h3>Gravitasi Newton</h3>
          <p>Setiap dua massa saling tarik-menarik. Gaya bertambah dengan massa dan berkurang dengan kuadrat jarak.</p>
          <code class="formula">F = G m₁m₂ / r²</code>
        </article>
      </div>
      <h3>Bentuk umum Hukum III</h3>
      <code class="formula">T² = 4π² a³ / [G (M + m)]</code>
      <p>Di sini M adalah massa benda pusat dan m massa pengorbit. Hukum Kepler adalah gambaran gerak orbit; gravitasi Newton menjelaskan gaya yang menghasilkan gerak itu. Untuk orbit dua benda relatif, percepatan gravitasinya dapat ditulis <code>a⃗ = −G(M + m) r⃗ / |r⃗|³</code>.</p>
      <div class="callout"><strong>Contoh:</strong> Jika sumbu semi-mayor Mars sekitar 1,52 AU, maka T ≈ √(1,52³) ≈ 1,87 tahun. Mars membutuhkan kira-kira 1,88 tahun Bumi untuk sekali mengelilingi Matahari.</div>
    </section>

    <section class="topic" id="blackhole">
      <div class="eyebrow">04 · Objek ekstrem di alam semesta</div>
      <h2>Apa itu black hole (lubang hitam)?</h2>
      <p>Black hole adalah wilayah ruang-waktu tempat materi terkonsentrasi begitu rapat sehingga, setelah melewati batas yang disebut horizon peristiwa, tidak ada materi atau cahaya yang dapat kembali keluar. Horizon peristiwa bukan permukaan padat; ia adalah batas di sekitar black hole.</p>
      <div class="grid">
        <article class="fact">
          <h3>Bagaimana terbentuk?</h3>
          <p>Black hole bermassa bintang dapat terbentuk ketika inti bintang masif runtuh pada akhir evolusinya. Black hole supermasif yang massanya jutaan hingga miliaran kali massa Matahari ditemukan di pusat banyak galaksi. Asal-usul semua black hole supermasif masih diteliti.</p>
        </article>
        <article class="fact">
          <h3>Bagaimana dideteksi?</h3>
          <p>Black hole tidak memancarkan cahaya dari dalam horizon, tetapi pengaruhnya dapat diamati: bintang mengorbit objek tak terlihat, gas panas di sekitarnya memancarkan radiasi, gelombang gravitasi muncul saat objek padat bergabung, atau gravitasi membelokkan cahaya latar.</p>
        </article>
      </div>
      <h3>Horizon dan ukuran</h3>
      <p>Untuk model sederhana black hole yang tidak berotasi dan tidak bermuatan, jari-jari Schwarzschild memberi ukuran horizon peristiwa:</p>
      <code class="formula">Rₛ = 2GM / c²</code>
      <p>Di sini G adalah konstanta gravitasi, M massa black hole, dan c kecepatan cahaya. Black hole nyata dapat berotasi, jadi rumus ini adalah pendekatan sederhana.</p>
      <div class="callout">Black hole bukan “penyedot kosmis” yang menarik semua benda dari jarak tak terbatas. Dari jauh, gravitasinya bergantung pada massa dan jarak seperti benda lain. Cakram akresi yang berpijar adalah gas panas di luar horizon, bukan cahaya yang keluar dari dalam black hole.</div>
      <div class="callout"><strong>Contoh:</strong> Jika Matahari diganti black hole dengan massa yang sama, orbit Bumi dari jarak jauh hampir tidak berubah karena massanya tetap sama. Bumi akan kehilangan cahaya dan panas Matahari, bukan langsung tersedot.</div>
      <p><a href="https://science.nasa.gov/universe/black-holes/" target="_blank" rel="noopener noreferrer">Baca penjelasan black hole dari NASA ↗</a></p>
    </section>

    <section class="topic" id="python">
      <div class="eyebrow">05 · Eksperimen komputasi</div>
      <h2>Menggambar orbit elips dengan Python</h2>
      <p>Contoh berikut menggambar orbit Mars dengan sumbu semi-mayor a dan eksentrisitas e. Matahari diletakkan di fokus (0, 0), bukan di pusat elips. Kode juga menghitung periode perkiraan dari Hukum III Kepler.</p>
      <pre><code>import math
import matplotlib
matplotlib.use("Agg")  # simpan gambar; tidak membuka jendela Tk
import matplotlib.pyplot as plt
import numpy as np

a = 1.524       # sumbu semi-mayor Mars, AU
e = 0.0934      # eksentrisitas orbit Mars
b = a * math.sqrt(1 - e**2)
E = np.linspace(0, 2 * math.pi, 720)

# Koordinat elips dengan Matahari pada fokus (0, 0)
x = a * (np.cos(E) - e)
y = b * np.sin(E)

fig, ax = plt.subplots(figsize=(6, 6))
ax.plot(x, y, label="Orbit Mars")
ax.scatter([0], [0], color="gold", s=100, label="Matahari (fokus)")
ax.set_aspect("equal", adjustable="box")
ax.set_xlabel("x (AU)")
ax.set_ylabel("y (AU)")
ax.grid(alpha=0.25)
ax.legend()
fig.savefig("orbit_mars.png", dpi=160, bbox_inches="tight")

periode_tahun = math.sqrt(a**3)  # massa pusat Matahari, a dalam AU
print(f"Periode orbit Mars ≈ {periode_tahun:.2f} tahun")</code></pre>
      <div class="callout">Contoh ini menggambar bentuk orbit dan menghitung periodenya; belum mengintegrasikan gaya gravitasi langkah demi langkah. <code>matplotlib.use("Agg")</code> dipasang sebelum <code>pyplot</code>, supaya hasil disimpan sebagai PNG tanpa membuka jendela Tk.</div>
      <div class="callout"><strong>Hasil yang diharapkan:</strong> Nilai periode Mars sekitar 1,88 tahun. Jika nilai <code>a</code> diganti menjadi 1 AU dan <code>e</code> mendekati nol, gambar menjadi hampir lingkaran dan periodenya sekitar 1 tahun.</div>
    </section>

    <section class="topic" id="arsip">
      <div class="eyebrow">06 · Data terbuka</div>
      <h2>Arsip untuk penelitian astronomi</h2>
      <div class="grid">
        <article class="fact">
          <h3>Mikulski Archive for Space Telescopes (MAST)</h3>
          <p>Arsip yang dikelola Space Telescope Science Institute, dengan data astronomi terutama pada panjang gelombang ultraviolet, optik, dan inframerah dekat. Koleksinya mencakup misi seperti Hubble, JWST, TESS, dan Roman. Pengguna dapat mencari data observasi, citra, spektrum, dan katalog.</p>
          <p><a href="https://archive.stsci.edu/" target="_blank" rel="noopener noreferrer">Buka arsip MAST ↗</a></p>
        </article>
        <article class="fact">
          <h3>ESA Gaia Archive</h3>
          <p>Arsip katalog dari misi Gaia milik ESA. Data rilisnya mencakup pengukuran posisi dan kecerlangan bintang; katalog tertentu juga menyediakan paralaks, gerak diri, dan kecepatan radial. Data ini membantu astronom mengukur jarak dan gerak bintang serta memetakan Bima Sakti.</p>
          <p><a href="https://gea.esac.esa.int/archive/" target="_blank" rel="noopener noreferrer">Buka ESA Gaia Archive ↗</a></p>
        </article>
      </div>
      <div class="callout">Katalog arsip adalah hasil pengamatan dengan metadata dan ketidakpastian. Periksa dokumentasi serta kolom data sebelum menarik kesimpulan ilmiah.</div>
      <div class="callout"><strong>Contoh penggunaan:</strong> Katalog Gaia mencatat paralaks bintang. Jika paralaksnya 10 milidetik busur (0,010 detik busur), jarak perkiraannya 1 ÷ 0,010 = 100 parsec, sebelum memperhitungkan ketidakpastian pengukuran.</div>
    </section>

    <section class="topic" id="zodiak">
      <div class="eyebrow">07 · Sains dan budaya</div>
      <h2>Apa hubungan zodiak dengan astronomi?</h2>
      <p>Hubungan astronominya adalah geometri langit: ekliptika melewati wilayah rasi-rasi yang dikenal sebagai zodiak. Dalam batas rasi modern, lintasan Matahari melewati 13 rasi, termasuk Ophiuchus. Rasi-rasi itu memiliki ukuran dan batas yang tidak sama.</p>
      <p>Astrologi membagi zodiak menjadi 12 tanda yang sama besar dan mengaitkannya dengan kepribadian atau ramalan. Pembagian itu bukan peta rasi modern; presesi sumbu Bumi juga mengubah posisi ekuinoks terhadap latar bintang selama ribuan tahun.</p>
      <div class="callout">Astronomi mengukur posisi dan gerak benda langit dengan observasi serta model yang dapat diuji. Klaim bahwa tanda zodiak menentukan karakter atau meramalkan kejadian tidak didukung bukti ilmiah yang konsisten.</div>
      <div class="callout"><strong>Contoh:</strong> Ekliptika melewati 13 rasi menurut batas resmi rasi modern, termasuk Ophiuchus. Ini berbeda dari astrologi populer yang membagi jalur Matahari menjadi 12 tanda dengan ukuran sama.</div>
    </section>

    <section class="topic" id="ilmuwan">
      <div class="eyebrow">08 · Orang-orang di balik pengetahuan</div>
      <h2>Ilmuwan astronomi</h2>
      <p>Pengetahuan astronomi berkembang lintas zaman dan budaya. Berikut beberapa tokoh yang kontribusinya membantu membangun astronomi modern.</p>
      <div class="grid">
        <article class="person">
          <h3>Hipparchus</h3>
          <span class="years">sekitar 190–120 SM</span>
          <p>Tokoh astronomi Yunani kuno yang dikaitkan dengan katalog bintang dan pengenalan presesi ekuinoks melalui perbandingan pengamatan langit.</p>
        </article>
        <article class="person">
          <h3>Al-Battani</h3>
          <span class="years">sekitar 858–929</span>
          <p>Astronom dan matematikawan yang membuat pengamatan serta tabel astronomi teliti dan mengembangkan penggunaan trigonometri dalam perhitungan langit.</p>
        </article>
        <article class="person">
          <h3>Nicolaus Copernicus</h3>
          <span class="years">1473–1543</span>
          <p>Mengusulkan model tata surya dengan Matahari dekat pusat, yang mengubah cara para ilmuwan menyusun gerak planet.</p>
        </article>
        <article class="person">
          <h3>Tycho Brahe</h3>
          <span class="years">1546–1601</span>
          <p>Mengumpulkan pengukuran posisi planet yang sangat teliti sebelum teleskop digunakan; datanya menjadi landasan penting bagi analisis Kepler.</p>
        </article>
        <article class="person">
          <h3>Johannes Kepler</h3>
          <span class="years">1571–1630</span>
          <p>Merumuskan tiga hukum gerak planet, termasuk orbit elips dan hubungan antara periode dengan ukuran orbit.</p>
        </article>
        <article class="person">
          <h3>Galileo Galilei</h3>
          <span class="years">1564–1642</span>
          <p>Pengamatan teleskopiknya menemukan satelit besar Jupiter dan menunjukkan fase Venus, bukti penting untuk memahami tata surya.</p>
        </article>
        <article class="person">
          <h3>Isaac Newton</h3>
          <span class="years">1642–1727</span>
          <p>Hukum gerak dan gravitasi universalnya memberi penjelasan fisika yang menyatukan gerak di Bumi dan orbit benda langit.</p>
        </article>
        <article class="person">
          <h3>Henrietta Swan Leavitt</h3>
          <span class="years">1868–1921</span>
          <p>Menemukan hubungan periode–luminositas bintang Cepheid, yang memungkinkan astronom memperkirakan jarak ke galaksi jauh.</p>
        </article>
        <article class="person">
          <h3>Vera Rubin</h3>
          <span class="years">1928–2016</span>
          <p>Pengukuran kurva rotasi galaksinya memberikan bukti kuat bahwa materi yang terlihat saja tidak cukup menjelaskan gerak bintang di galaksi.</p>
        </article>
      </div>
      <div class="callout"><strong>Contoh cara sains berkembang:</strong> Pengamatan Tycho Brahe yang teliti memberi data bagi Kepler untuk merumuskan orbit elips. Galileo kemudian melihat empat satelit besar Jupiter—bukti bahwa tidak semua benda langit mengorbit Bumi.</div>
    </section>

    <section class="topic" id="rujukan">
      <div class="eyebrow">Bacaan lanjutan</div>
      <h2>Sumber dan arsip</h2>
      <div class="resource-links">
        <a href="https://science.nasa.gov/solar-system/orbits-and-keplers-laws/" target="_blank" rel="noopener noreferrer">NASA: Hukum Kepler ↗</a>
        <a href="https://science.nasa.gov/universe/black-holes/" target="_blank" rel="noopener noreferrer">NASA: Black holes ↗</a>
        <a href="https://archive.stsci.edu/" target="_blank" rel="noopener noreferrer">MAST ↗</a>
        <a href="https://gea.esac.esa.int/archive/" target="_blank" rel="noopener noreferrer">ESA Gaia Archive ↗</a>
        <a href="https://www.iau.org/" target="_blank" rel="noopener noreferrer">International Astronomical Union ↗</a>
      </div>
      <h3>Video penjelasan di YouTube</h3>
      <div class="resource-links">
        <a href="https://www.youtube.com/results?search_query=astronomy+right+ascension+declination+explained" target="_blank" rel="noopener noreferrer">Koordinat langit ↗</a>
        <a href="https://www.youtube.com/results?search_query=NASA+ecliptic+plane+explained" target="_blank" rel="noopener noreferrer">Ekliptika ↗</a>
        <a href="https://www.youtube.com/results?search_query=NASA+Kepler+laws+of+planetary+motion" target="_blank" rel="noopener noreferrer">Hukum Kepler ↗</a>
        <a href="https://www.youtube.com/results?search_query=NASA+black+hole+explained" target="_blank" rel="noopener noreferrer">Lubang hitam ↗</a>
        <a href="https://www.youtube.com/results?search_query=NASA+astronomy+archives+Gaia+parallax" target="_blank" rel="noopener noreferrer">Arsip dan jarak bintang ↗</a>
        <a href="https://www.youtube.com/results?search_query=astronomy+constellations+zodiac+ecliptic+explained" target="_blank" rel="noopener noreferrer">Rasi dan zodiak ↗</a>
      </div>
    </section>

    <footer>
      <a class="back-link" href="/solar">Kembali ke visualizer orbit</a>
      <span>Materi edukasi ringkas; orbit dan angka pada contoh merupakan pendekatan.</span>
      <span>By AlifFirstzy</span>
    </footer>
  </main>
  <script>
    const ambientButton = document.createElement("button");
    ambientButton.type = "button";
    ambientButton.id = "ambient-sound";
    ambientButton.setAttribute("aria-label", "Aktifkan backsound");
    ambientButton.title = "Aktifkan backsound";
    ambientButton.textContent = "🔇";
    ambientButton.style.cssText = "position:fixed;right:18px;bottom:18px;z-index:1000;width:48px;height:48px;padding:0;border-radius:50%;font-size:22px;border:1px solid #526b8e;background:#17243a;color:#fff;box-shadow:0 8px 24px #0008;cursor:pointer;";
    document.body.appendChild(ambientButton);
    let ambientContext=null, ambientGain=null, ambientPlaying=false;
    function createAmbientSound() {
      ambientContext = new (window.AudioContext || window.webkitAudioContext)();
      ambientGain = ambientContext.createGain();
      ambientGain.gain.value = 0;
      const filter = ambientContext.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 820;
      ambientGain.connect(filter);
      filter.connect(ambientContext.destination);
      const echo = ambientContext.createDelay(2);
      const feedback = ambientContext.createGain();
      const echoGain = ambientContext.createGain();
      echo.delayTime.value = .75;
      feedback.gain.value = .2;
      echoGain.gain.value = .18;
      filter.connect(echo);
      echo.connect(feedback);
      feedback.connect(echo);
      echo.connect(echoGain);
      echoGain.connect(ambientContext.destination);
      [55,82.41,110,164.81,220].forEach((frequency,index)=>{
        const oscillator = ambientContext.createOscillator();
        const voiceGain = ambientContext.createGain();
        oscillator.type = index===0||index===2?"sine":"triangle";
        oscillator.frequency.value = frequency;
        oscillator.detune.value = [-3,4,0,-4,3][index];
        voiceGain.gain.value = index===0?.34:.22;
        oscillator.connect(voiceGain);
        voiceGain.connect(ambientGain);
        oscillator.start();
      });
      const lfo = ambientContext.createOscillator();
      const lfoGain = ambientContext.createGain();
      lfo.frequency.value = 0.08;
      lfoGain.gain.value = 130;
      lfo.connect(lfoGain);
      lfoGain.connect(filter.frequency);
      lfo.start();
    }
    ambientButton.addEventListener("click", async ()=>{
      if(!ambientContext) createAmbientSound();
      await ambientContext.resume();
      ambientPlaying=!ambientPlaying;
      const now=ambientContext.currentTime;
      ambientGain.gain.cancelScheduledValues(now);
      ambientGain.gain.setValueAtTime(ambientGain.gain.value,now);
      ambientGain.gain.linearRampToValueAtTime(ambientPlaying?.18:0,now+.8);
      ambientButton.textContent=ambientPlaying?"🔊":"🔇";
      ambientButton.setAttribute("aria-label",ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound");
      ambientButton.title=ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound";
      localStorage.setItem("astronomyAmbientEnabled",ambientPlaying?"true":"false");
    });
  </script>
</body>
</html>
"""

ASTRONOMY_LESSONS_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Pelajaran Astronomi</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: "Segoe UI", sans-serif;
      background: #070b16;
      color: #e8eefb;
      --panel: #111a2b;
      --line: #273650;
      --muted: #aab8cf;
      --accent: #91cfff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background:
        radial-gradient(ellipse at 18% 8%, #18335b 0, transparent 34%),
        radial-gradient(ellipse at 82% 25%, #2c194c 0, transparent 32%),
        #070b16;
    }
    a { color: #a7d4ff; }
    a:focus-visible, button:focus-visible, input:focus-visible {
      outline: 2px solid #79d6ef;
      outline-offset: 3px;
    }
    .app { width: min(1120px, 100%); margin: 0 auto; padding: 22px; }
    .topbar, .topnav { display: flex; align-items: center; gap: 12px; }
    .topbar { justify-content: space-between; margin-bottom: 22px; }
    .brand { color: #e8eefb; font-weight: 800; letter-spacing: .12em; text-decoration: none; }
    .topnav { flex-wrap: wrap; justify-content: flex-end; }
    .topnav a { text-decoration: none; }
    .hero, .lesson, .glossary {
      border: 1px solid var(--line);
      border-radius: 14px;
      background: linear-gradient(145deg, #121e33ed, #0d1525ed);
      box-shadow: 0 10px 35px #02050b40;
    }
    .hero { padding: clamp(22px, 5vw, 42px); }
    .eyebrow { color: var(--accent); font-size: 12px; letter-spacing: .12em; text-transform: uppercase; }
    h1 { margin: 8px 0 12px; font-size: clamp(30px, 5vw, 48px); line-height: 1.1; }
    h2 { margin: 0 0 12px; font-size: clamp(21px, 3vw, 27px); }
    h3 { margin: 0 0 7px; font-size: 16px; }
    p, li { color: #c1cce0; line-height: 1.7; }
    .hero p { max-width: 780px; margin-bottom: 0; }
    .toc {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 8px;
      margin: 16px 0;
    }
    .toc a, .lesson-link {
      padding: 10px 12px;
      border: 1px solid #304463;
      border-radius: 9px;
      background: #101a2d;
      color: #c8d8ef;
      text-decoration: none;
    }
    .toc a:hover, .lesson-link:hover { border-color: #79b9e8; background: #172945; }
    button {
      border: 1px solid #405776;
      border-radius: 8px;
      padding: 8px 11px;
      background: #1a2840;
      color: #e8eefb;
      font: inherit;
      cursor: pointer;
    }
    button:hover { background: #263a5b; }
    .lesson, .glossary, .sources-section { margin: 14px 0; padding: clamp(18px, 4vw, 28px); scroll-margin-top: 85px; }
    .lesson > p:first-of-type { margin-top: 0; }
    .lesson-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
    .lesson-card {
      padding: 14px;
      border: 1px solid #293a56;
      border-radius: 10px;
      background: #111d31;
    }
    .lesson-card p { margin: 0; font-size: 14px; }
    .callout {
      margin-top: 13px;
      padding: 12px 15px;
      border-left: 3px solid #79b9e8;
      background: #13223a;
      color: #d0dced;
      line-height: 1.7;
    }
    .glossary dl { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .glossary dl div { padding: 12px; border: 1px solid #293a56; border-radius: 9px; background: #111d31; }
    .glossary dt { color: #e8eefb; font-weight: 700; }
    .glossary dd { margin: 4px 0 0; color: #c1cce0; line-height: 1.6; }
    .sources { display: flex; flex-wrap: wrap; gap: 10px; }
    footer { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; margin: 22px 2px 8px; color: #8e9bb4; font-size: 12px; }
    @media (max-width: 650px) {
      .app { padding: 14px; }
      .topbar { align-items: flex-start; flex-direction: column; }
      .topnav { justify-content: flex-start; }
      .lesson-grid, .glossary dl { grid-template-columns: 1fr; }
      footer { flex-direction: column; }
    }
  </style>
</head>
<body>
  <main class="app">
    <header class="topbar">
      <a class="brand" href="/">ASTRONOMI</a>
      <nav class="topnav" aria-label="Navigasi utama">
        <a href="/">Beranda</a>
        <a href="/solar">Solar System</a>
        <a href="/learn">Panduan Astronomi</a>
        <a href="/game">COSMIC QUEST</a>
      </nav>
    </header>

    <section class="hero">
      <div class="eyebrow">Kurikulum pengantar · 12 tema</div>
      <h1>Pelajaran Astronomi</h1>
      <p>Jelajahi alam semesta dari cara membaca langit sampai galaksi dan kosmologi. Setiap tema berisi konsep inti, contoh, dan istilah penting. Materi ini memberi peta besar astronomi; tiap bidang masih punya banyak topik lanjutan.</p>
    </section>

    <nav class="toc" aria-label="Daftar tema pelajaran">
      <a href="#dasar">1. Dasar dan skala</a>
      <a href="#pengamatan">2. Mengamati langit</a>
      <a href="#bumi-bulan">3. Bumi, Bulan, Matahari</a>
      <a href="#tata-surya">4. Tata Surya</a>
      <a href="#orbit">5. Orbit dan gravitasi</a>
      <a href="#matahari">6. Matahari</a>
      <a href="#bintang">7. Bintang</a>
      <a href="#objek-ekstrem">8. Objek kosmik ekstrem</a>
      <a href="#eksoplanet">9. Eksoplanet dan kehidupan</a>
      <a href="#galaksi">10. Galaksi</a>
      <a href="#kosmologi">11. Kosmologi</a>
      <a href="#eksplorasi">12. Eksplorasi antariksa</a>
      <a href="#glosarium">Glosarium</a>
      <a href="#bacaan">Sumber tepercaya</a>
    </nav>

    <section class="lesson" id="dasar">
      <div class="eyebrow">Tema 1 · Pengantar</div>
      <h2>Dasar astronomi dan skala alam semesta</h2>
      <p>Astronomi mempelajari benda dan peristiwa di luar Bumi dengan pengamatan, pengukuran, dan model fisika. Ukuran di langit begitu besar sehingga astronom memakai satuan khusus.</p>
      <div class="callout"><strong>Contoh:</strong> Bintang berparalaks 0,1 detik busur berjarak sekitar 10 parsec, atau 32,6 tahun cahaya. Artinya, cahaya yang kita lihat hari ini meninggalkan bintang itu sekitar 32 tahun lalu. <a href="https://www.youtube.com/results?search_query=astronomy+parallax+distance+explained" target="_blank" rel="noopener noreferrer">Video paralaks ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>AU, tahun cahaya, dan parsec</h3><p>Satu AU adalah jarak rata-rata Bumi–Matahari, sekitar 149,6 juta km. Tahun cahaya adalah jarak yang ditempuh cahaya dalam setahun, bukan satuan waktu. Satu parsec sekitar 3,26 tahun cahaya.</p></article>
        <article class="lesson-card"><h3>Melihat ke masa lalu</h3><p>Cahaya perlu waktu untuk sampai kepada kita. Matahari terlihat seperti sekitar 8 menit yang lalu; galaksi jauh terlihat sebagaimana keadaannya pada masa lampau.</p></article>
        <article class="lesson-card"><h3>Jarak bintang</h3><p>Paralaks mengukur perubahan kecil posisi tampak bintang saat Bumi mengitari Matahari. Untuk objek yang lebih jauh, astronom menggunakan metode lain seperti bintang variabel dan supernova sebagai penanda jarak.</p></article>
        <article class="lesson-card"><h3>Spektrum dan pergeseran merah</h3><p>Cahaya dapat diuraikan menjadi spektrum. Garis spektrumnya membantu mengukur unsur, suhu, dan gerak; pergeseran merah pada galaksi jauh menjadi salah satu petunjuk pemuaian alam semesta.</p></article>
      </div>
    </section>

    <section class="lesson" id="pengamatan">
      <div class="eyebrow">Tema 2 · Mengamati</div>
      <h2>Membaca langit dan alat pengamatan</h2>
      <p>Langit tampak bergerak karena Bumi berotasi dan mengorbit. Pengamat dapat menjelaskan posisi benda memakai koordinat, lalu mengumpulkan lebih banyak cahaya dengan teleskop.</p>
      <div class="callout"><strong>Contoh pengamatan:</strong> Catat posisi Mars terhadap bintang latar pada dua tanggal berbeda. Mars tampak bergeser karena ia mengorbit Matahari; pergeseran itu bukan karena bintang-bintangnya berpindah bersama Mars. <a href="https://www.youtube.com/results?search_query=NASA+how+telescopes+work+astronomy" target="_blank" rel="noopener noreferrer">Video teleskop dan pengamatan ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Rasi dan bintang</h3><p>Rasi bintang adalah pola arah pandang yang membantu membagi peta langit. Bintang dalam satu rasi belum tentu berdekatan di ruang angkasa; jaraknya dari Bumi bisa sangat berbeda.</p></article>
        <article class="lesson-card"><h3>Koordinat langit</h3><p>Asensio rekta dan deklinasi membentuk sistem ekuatorial seperti bujur dan lintang. Altitude dan azimuth menyatakan arah benda relatif terhadap horizon pengamat.</p></article>
        <article class="lesson-card"><h3>Teleskop</h3><p>Teleskop mengumpulkan dan memfokuskan cahaya. Ada teleskop optik, radio, inframerah, ultraviolet, sinar-X, dan gamma; atmosfer Bumi hanya meneruskan sebagian rentang gelombang tersebut.</p></article>
        <article class="lesson-card"><h3>Kondisi pengamatan</h3><p>Langit gelap, cuaca stabil, dan horizon terbuka membantu pengamatan. Polusi cahaya mengurangi kontras benda redup, sementara teleskop antariksa dapat mengamati panjang gelombang yang terserap atmosfer.</p></article>
      </div>
    </section>

    <section class="lesson" id="bumi-bulan">
      <div class="eyebrow">Tema 3 · Lingkungan kita</div>
      <h2>Bumi, Bulan, dan Matahari</h2>
      <p>Gerak Bumi dan Bulan membentuk pola siang-malam, musim, fase Bulan, gerhana, serta pasang surut.</p>
      <div class="callout"><strong>Contoh:</strong> Saat Bulan tampak sabit, bentuknya tidak berubah dan bukan selalu tertutup bayangan Bumi. Kita melihat bagian siang Bulan dari sudut yang berbeda; bayangan Bumi menyebabkan gerhana Bulan hanya pada susunan posisi tertentu. <a href="https://www.youtube.com/results?search_query=NASA+Earth+seasons+Moon+phases" target="_blank" rel="noopener noreferrer">Video Bumi dan Bulan ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Rotasi dan revolusi Bumi</h3><p>Rotasi Bumi menimbulkan pergantian siang dan malam. Satu revolusi mengelilingi Matahari berlangsung sekitar 365,24 hari.</p></article>
        <article class="lesson-card"><h3>Mengapa ada musim?</h3><p>Sumbu Bumi miring sekitar 23,4° terhadap bidang orbit. Kemiringan ini mengubah sudut datang sinar dan lama siang sepanjang tahun; musim bukan terutama akibat Bumi lebih dekat atau jauh dari Matahari.</p></article>
        <article class="lesson-card"><h3>Fase Bulan dan gerhana</h3><p>Fase Bulan terjadi karena bagian Bulan yang tersinari dan terlihat dari Bumi berubah. Gerhana Bulan terjadi ketika Bulan masuk bayangan Bumi; gerhana Matahari terjadi saat Bulan menutupi Matahari dari pandangan sebagian wilayah Bumi.</p></article>
        <article class="lesson-card"><h3>Pasang surut</h3><p>Tarikan gravitasi Bulan dan Matahari, bersama gerak sistem Bumi, menyebabkan pasang surut. Bulan memberi pengaruh terbesar pada pasang laut Bumi karena jaraknya lebih dekat.</p></article>
      </div>
    </section>

    <section class="lesson" id="tata-surya">
      <div class="eyebrow">Tema 4 · Keluarga Matahari</div>
      <h2>Tata Surya dan benda-benda kecil</h2>
      <p>Tata Surya terbentuk sekitar 4,6 miliar tahun lalu dari awan gas dan debu. Matahari berada di pusat gravitasi sistem; delapan planet mengorbitnya.</p>
      <div class="callout"><strong>Contoh skala:</strong> Bumi berjarak rata-rata 1 AU dari Matahari, sedangkan Neptunus sekitar 30 AU. Jadi, skala jarak antarplanet sangat besar dibanding ukuran planet itu sendiri. <a href="https://www.youtube.com/results?search_query=NASA+solar+system+planets+explained" target="_blank" rel="noopener noreferrer">Video Tata Surya ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Planet dalam</h3><p>Merkurius, Venus, Bumi, dan Mars adalah planet berbatu. Jupiter dan Saturnus adalah raksasa gas; Uranus dan Neptunus adalah raksasa es.</p></article>
        <article class="lesson-card"><h3>Bulan dan planet katai</h3><p>Planet memiliki satelit alami dengan ragam ukuran dan lingkungan. Pluto, Ceres, Eris, Haumea, dan Makemake termasuk planet katai; Pluto belum membersihkan lingkungan orbitnya.</p></article>
        <article class="lesson-card"><h3>Asteroid dan komet</h3><p>Asteroid kebanyakan kaya batuan atau logam; komet mengandung es dan debu yang dapat membentuk koma serta ekor saat mendekati Matahari. Banyak asteroid berada di sabuk antara Mars dan Jupiter.</p></article>
        <article class="lesson-card"><h3>Meteoroid, meteor, meteorit</h3><p>Meteoroid adalah pecahan kecil di ruang angkasa. Kilatan saat masuk atmosfer disebut meteor; sisa yang mencapai permukaan disebut meteorit.</p></article>
      </div>
    </section>

    <section class="lesson" id="orbit">
      <div class="eyebrow">Tema 5 · Gerak langit</div>
      <h2>Orbit, gravitasi, dan hukum Kepler</h2>
      <p>Orbit adalah gerak benda yang terus jatuh mengitari benda lain. Gravitasi mengubah arah geraknya; kecepatan menyamping membuat benda tidak langsung jatuh ke pusat.</p>
      <div class="callout"><strong>Contoh hitungan:</strong> Mars memiliki sumbu semi-mayor sekitar 1,52 AU. Dengan T² ≈ a³, periodenya sekitar √(1,52³) = 1,87 tahun Bumi, dekat dengan nilai sebenarnya 1,88 tahun. <a href="https://www.youtube.com/results?search_query=NASA+Kepler+laws+orbits+explained" target="_blank" rel="noopener noreferrer">Video hukum Kepler ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Hukum Kepler I</h3><p>Orbit planet berbentuk elips, dengan Matahari berada di salah satu fokus. Lingkaran adalah bentuk khusus elips.</p></article>
        <article class="lesson-card"><h3>Hukum Kepler II</h3><p>Garis planet–Matahari menyapu luas yang sama dalam waktu yang sama. Planet bergerak lebih cepat ketika dekat Matahari dan lebih lambat ketika jauh.</p></article>
        <article class="lesson-card"><h3>Hukum Kepler III</h3><p>Untuk benda yang mengorbit massa pusat yang sama, kuadrat periode orbit sebanding dengan pangkat tiga sumbu semi-mayor: <strong>T² ∝ a³</strong>.</p></article>
        <article class="lesson-card"><h3>Newton dan rotasi planet</h3><p>Gravitasi Newton menjelaskan gaya yang mengatur orbit. Rotasi poros planet bukan akibat hukum Kepler; putaran awal dari piringan pembentuk planet dipertahankan oleh momentum sudut dan kemudian diubah tumbukan serta gaya pasang surut.</p></article>
      </div>
    </section>

    <section class="lesson" id="matahari">
      <div class="eyebrow">Tema 6 · Bintang terdekat</div>
      <h2>Matahari dan cuaca antariksa</h2>
      <p>Matahari adalah bintang deret utama yang menghasilkan energi melalui fusi nuklir di intinya. Aktivitasnya memengaruhi ruang antariksa dan teknologi di sekitar Bumi.</p>
      <div class="callout"><strong>Contoh dampak:</strong> Lontaran massa korona yang mengarah ke Bumi dapat mengganggu satelit dan jaringan listrik. Partikel dari interaksi dengan magnetosfer juga dapat membuat aurora terlihat lebih dekat ke khatulistiwa daripada biasanya. <a href="https://www.youtube.com/results?search_query=NASA+Sun+solar+activity+space+weather" target="_blank" rel="noopener noreferrer">Video cuaca antariksa ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Lapisan Matahari</h3><p>Bagian utamanya meliputi inti, zona radiatif, zona konvektif, fotosfer, kromosfer, dan korona. Fotosfer adalah lapisan yang tampak sebagai permukaan Matahari.</p></article>
        <article class="lesson-card"><h3>Fusi dan energi</h3><p>Di inti yang sangat panas dan rapat, inti hidrogen bergabung melalui rangkaian reaksi menjadi helium. Sebagian massa berubah menjadi energi sesuai hubungan E = mc².</p></article>
        <article class="lesson-card"><h3>Bintik dan letupan</h3><p>Medan magnet Matahari membentuk bintik, suar Matahari, dan lontaran massa korona. Aktivitas ini berubah dalam siklus yang rata-rata sekitar sebelas tahun.</p></article>
        <article class="lesson-card"><h3>Angin surya dan aurora</h3><p>Angin surya membawa partikel bermuatan ke ruang antariksa. Saat berinteraksi dengan magnetosfer Bumi, partikel dapat memicu aurora dan mengganggu komunikasi atau satelit.</p></article>
      </div>
    </section>

    <section class="lesson" id="bintang">
      <div class="eyebrow">Tema 7 · Siklus hidup bintang</div>
      <h2>Bintang, dari kelahiran hingga sisa akhirnya</h2>
      <p>Bintang lahir ketika gumpalan gas di awan molekul runtuh oleh gravitasi. Massa awal bintang sangat memengaruhi suhu, umur, dan akhir kehidupannya.</p>
      <div class="callout"><strong>Contoh:</strong> Matahari tidak cukup masif untuk meledak sebagai supernova. Setelah menjadi raksasa merah, Matahari diperkirakan melepas lapisan luarnya dan menyisakan katai putih. <a href="https://www.youtube.com/results?search_query=NASA+star+life+cycle+explained" target="_blank" rel="noopener noreferrer">Video siklus hidup bintang ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Awan dan protobintang</h3><p>Gas dan debu yang runtuh membentuk protobintang. Ketika inti cukup panas untuk memulai fusi hidrogen, bintang memasuki tahap deret utama.</p></article>
        <article class="lesson-card"><h3>Warna dan suhu</h3><p>Warna bintang berkaitan dengan suhu permukaan: bintang biru umumnya lebih panas daripada yang merah. Spektrum memberi informasi suhu, komposisi, dan gerak.</p></article>
        <article class="lesson-card"><h3>Bintang bermassa rendah-menengah</h3><p>Setelah bahan bakar inti menipis, bintang seperti Matahari mengembang menjadi raksasa merah, melepaskan lapisan luar sebagai nebula planeter, dan menyisakan katai putih.</p></article>
        <article class="lesson-card"><h3>Bintang masif</h3><p>Bintang masif dapat berakhir sebagai supernova. Inti yang tersisa dapat menjadi bintang neutron atau, bila cukup masif, lubang hitam.</p></article>
      </div>
    </section>

    <section class="lesson" id="objek-ekstrem">
      <div class="eyebrow">Tema 8 · Lingkungan ekstrem</div>
      <h2>Nebula, bintang neutron, dan lubang hitam</h2>
      <p>Alam semesta memiliki objek dengan gravitasi dan kerapatan ekstrem. Astronom mempelajarinya dari cahaya, gerak materi, dan gelombang yang mereka hasilkan.</p>
      <div class="callout"><strong>Contoh:</strong> Gas yang jatuh menuju lubang hitam dapat memanas dan bersinar di luar horizon peristiwa. Cahaya itu berasal dari gas di luar horizon, bukan dari bagian dalam lubang hitam. <a href="https://www.youtube.com/results?search_query=NASA+black+hole+event+horizon+explained" target="_blank" rel="noopener noreferrer">Video lubang hitam ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Nebula</h3><p>Nebula adalah awan gas dan debu antarbintang. Sebagiannya menjadi tempat lahir bintang; lainnya merupakan gas yang dilepaskan bintang atau sisa ledakan.</p></article>
        <article class="lesson-card"><h3>Bintang neutron dan pulsar</h3><p>Bintang neutron adalah sisa inti bintang yang amat padat. Pulsar merupakan bintang neutron berputar yang pancaran radiasinya menyapu Bumi seperti berkas mercusuar.</p></article>
        <article class="lesson-card"><h3>Lubang hitam</h3><p>Di dalam horizon peristiwa lubang hitam, cahaya tidak dapat melarikan diri. Lubang hitam tidak menyedot semua benda dari jauh; pengaruh gravitasi luarnya ditentukan massa dan jarak.</p></article>
        <article class="lesson-card"><h3>Akresi dan gelombang gravitasi</h3><p>Gas yang jatuh ke objek kompak dapat membentuk cakram akresi panas. Tabrakan lubang hitam atau bintang neutron dapat menghasilkan gelombang gravitasi, riak ruang-waktu yang terdeteksi di Bumi.</p></article>
      </div>
    </section>

    <section class="lesson" id="eksoplanet">
      <div class="eyebrow">Tema 9 · Dunia di bintang lain</div>
      <h2>Eksoplanet dan pencarian kehidupan</h2>
      <p>Eksoplanet adalah planet yang mengorbit bintang selain Matahari. Ribuan telah ditemukan dengan berbagai metode, dan tiap metode memberi jenis informasi yang berbeda.</p>
      <div class="callout"><strong>Contoh metode transit:</strong> Jika planet melintas di depan bintangnya, kecerlangan bintang turun sedikit dan berulang. Kedalaman penurunan memberi petunjuk ukuran planet relatif terhadap bintang, tetapi tidak langsung membuktikan ada kehidupan. <a href="https://www.youtube.com/results?search_query=NASA+exoplanet+transit+method+explained" target="_blank" rel="noopener noreferrer">Video metode transit ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Transit dan kecepatan radial</h3><p>Transit mengukur peredupan bintang ketika planet melintas di depannya. Kecepatan radial mendeteksi goyangan bintang akibat tarikan gravitasi planet.</p></article>
        <article class="lesson-card"><h3>Metode lainnya</h3><p>Pencitraan langsung memisahkan cahaya planet dari bintangnya pada kondisi tertentu. Pelensaan mikro gravitasi juga dapat mengungkap planet yang jauh.</p></article>
        <article class="lesson-card"><h3>Zona laik huni</h3><p>Zona laik huni adalah rentang jarak yang, dengan kondisi atmosfer yang sesuai, memungkinkan air cair di permukaan. Berada di zona ini tidak membuktikan planet memiliki kehidupan.</p></article>
        <article class="lesson-card"><h3>Biosignatur dengan hati-hati</h3><p>Gas tertentu di atmosfer dapat menjadi petunjuk yang perlu diteliti, tetapi proses nonbiologis juga bisa menghasilkan gas serupa. Sampai kini belum ada kehidupan di luar Bumi yang terkonfirmasi.</p></article>
      </div>
    </section>

    <section class="lesson" id="galaksi">
      <div class="eyebrow">Tema 10 · Kota-kota bintang</div>
      <h2>Bima Sakti, galaksi, dan struktur kosmik</h2>
      <p>Galaksi adalah sistem besar berisi bintang, gas, debu, dan materi gelap yang terikat oleh gravitasi. Alam semesta berisi galaksi dalam jumlah sangat besar.</p>
      <div class="callout"><strong>Contoh:</strong> Galaksi Andromeda berjarak sekitar 2,5 juta tahun cahaya. Cahayanya yang kita amati sekarang memulai perjalanan saat nenek moyang manusia belum muncul. <a href="https://www.youtube.com/results?search_query=NASA+Milky+Way+Andromeda+galaxies+explained" target="_blank" rel="noopener noreferrer">Video galaksi ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Rumah kita: Bima Sakti</h3><p>Bima Sakti adalah galaksi spiral berbatang. Tata Surya berada di salah satu lengan spiral, jauh dari pusat galaksi yang memiliki objek kompak supermasif.</p></article>
        <article class="lesson-card"><h3>Bentuk galaksi</h3><p>Galaksi dapat berbentuk spiral, elips, atau tak beraturan. Tabrakan dan penggabungan galaksi dapat mengubah bentuk serta memicu pembentukan bintang.</p></article>
        <article class="lesson-card"><h3>Gugus dan jaringan kosmik</h3><p>Galaksi berkumpul dalam kelompok dan gugus. Pada skala terbesar, materi tersusun dalam jaringan kosmik dengan filamen dan rongga luas.</p></article>
        <article class="lesson-card"><h3>Materi gelap</h3><p>Gerak galaksi dan pelensaan gravitasi menunjukkan adanya massa yang tidak terlihat langsung. Materi gelap adalah nama untuk komponen yang disimpulkan dari gravitasi; hakikat partikelnya belum diketahui.</p></article>
      </div>
    </section>

    <section class="lesson" id="kosmologi">
      <div class="eyebrow">Tema 11 · Sejarah dan masa depan kosmos</div>
      <h2>Kosmologi dan alam semesta</h2>
      <p>Kosmologi mempelajari asal-usul, struktur, evolusi, dan masa depan alam semesta sebagai keseluruhan.</p>
      <div class="callout"><strong>Contoh bukti:</strong> Cahaya galaksi jauh umumnya bergeser ke panjang gelombang lebih merah karena pemuaian ruang. Latar gelombang mikro kosmik adalah cahaya purba yang dilepaskan ketika alam semesta berusia sekitar 380.000 tahun. <a href="https://www.youtube.com/results?search_query=NASA+Big+Bang+cosmic+microwave+background+explained" target="_blank" rel="noopener noreferrer">Video kosmologi ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Big Bang</h3><p>Model Big Bang menyatakan alam semesta awal sangat panas dan rapat, lalu ruang mengembang dan mendingin. Usia alam semesta diperkirakan sekitar 13,8 miliar tahun.</p></article>
        <article class="lesson-card"><h3>Pemuaian alam semesta</h3><p>Pada skala besar, jarak antargalaksi rata-rata bertambah seiring waktu. Ini bukan ledakan dari satu titik di ruang kosong; ruang itu sendiri mengembang.</p></article>
        <article class="lesson-card"><h3>Latar gelombang mikro kosmik</h3><p>CMB adalah cahaya purba yang dilepaskan ketika alam semesta menjadi cukup dingin agar cahaya dapat bergerak bebas, sekitar 380 ribu tahun setelah awal pemuaian.</p></article>
        <article class="lesson-card"><h3>Energi gelap dan pertanyaan terbuka</h3><p>Pengamatan menunjukkan pemuaian kosmik saat ini dipercepat. Istilah energi gelap merangkum penyebab yang belum dipahami; banyak rincian kosmologi masih menjadi penelitian aktif.</p></article>
      </div>
    </section>

    <section class="lesson" id="eksplorasi">
      <div class="eyebrow">Tema 12 · Cara ilmu berkembang</div>
      <h2>Teleskop, misi antariksa, dan penelitian</h2>
      <p>Astronomi modern menggabungkan pengamatan dari darat dan antariksa, analisis data, fisika, serta kerja sama ilmuwan dari banyak bidang.</p>
      <div class="callout"><strong>Contoh kerja ilmiah:</strong> Peneliti mengukur cahaya objek, mencatat ketidakpastian, lalu membandingkan hasil dengan prediksi. Gambar teleskop dapat diberi warna untuk menampilkan panjang gelombang yang tidak terlihat mata; warna itu membantu analisis, bukan selalu warna asli objek. <a href="https://www.youtube.com/results?search_query=NASA+space+exploration+missions+telescopes" target="_blank" rel="noopener noreferrer">Video eksplorasi antariksa ↗</a></div>
      <div class="lesson-grid">
        <article class="lesson-card"><h3>Mengamati banyak panjang gelombang</h3><p>Radio, inframerah, cahaya tampak, ultraviolet, sinar-X, dan gamma mengungkap proses yang berbeda. Pengamatan multi-panjang-gelombang membantu menyusun gambaran lebih utuh.</p></article>
        <article class="lesson-card"><h3>Misi robotik dan manusia</h3><p>Satelit dan teleskop mengamati dari orbit; wahana terbang lintas, pengorbit, pendarat, dan rover meneliti dunia lain. Misi berawak juga menguji cara manusia bekerja di lingkungan antariksa.</p></article>
        <article class="lesson-card"><h3>Data dan metode ilmiah</h3><p>Peneliti mengkalibrasi data, memperhitungkan ketidakpastian, membandingkan hipotesis, lalu membagikan hasil agar dapat diuji. Citra teleskop sering diproses untuk menampilkan informasi yang terukur.</p></article>
        <article class="lesson-card"><h3>Mulai mengamati sendiri</h3><p>Mulailah dari fase Bulan, planet terang, dan rasi yang mudah dikenali. Catat waktu, lokasi, cuaca, serta alat; gunakan peta langit dan lindungi mata saat mengamati Matahari.</p></article>
      </div>
      <div class="callout"><strong>Keselamatan:</strong> jangan pernah melihat Matahari langsung melalui teleskop atau teropong tanpa filter Matahari khusus yang terpasang dengan benar di bagian depan alat.</div>
    </section>

    <section class="glossary" id="glosarium">
      <div class="eyebrow">Referensi cepat</div>
      <h2>Glosarium astronomi</h2>
      <dl>
        <div><dt>AU</dt><dd>Satuan jarak yang mendekati jarak rata-rata Bumi–Matahari.</dd></div>
        <div><dt>Tahun cahaya</dt><dd>Jarak yang ditempuh cahaya selama satu tahun.</dd></div>
        <div><dt>Eksoplanet</dt><dd>Planet yang mengorbit bintang selain Matahari.</dd></div>
        <div><dt>Perihelion dan aphelion</dt><dd>Titik orbit terdekat dan terjauh dari Matahari.</dd></div>
        <div><dt>Spektrum</dt><dd>Pola intensitas cahaya menurut panjang gelombangnya.</dd></div>
        <div><dt>Redshift</dt><dd>Pergeseran cahaya ke panjang gelombang lebih panjang.</dd></div>
        <div><dt>Horizon peristiwa</dt><dd>Batas pada lubang hitam tempat cahaya dari dalam tidak dapat lolos.</dd></div>
        <div><dt>CMB</dt><dd>Latar gelombang mikro kosmik, cahaya purba dari alam semesta awal.</dd></div>
      </dl>
    </section>

    <section class="sources-section" id="bacaan">
      <div class="eyebrow">Lanjutkan belajar</div>
      <h2>Sumber tepercaya dan panduan lanjutan</h2>
      <p>Untuk materi lebih dalam, mulailah dari lembaga astronomi dan misi yang menerbitkan data serta penjelasan ilmiah.</p>
      <div class="sources">
        <a class="lesson-link" href="https://science.nasa.gov/solar-system/" target="_blank" rel="noopener noreferrer">NASA · Tata Surya ↗</a>
        <a class="lesson-link" href="https://science.nasa.gov/universe/" target="_blank" rel="noopener noreferrer">NASA · Alam Semesta ↗</a>
        <a class="lesson-link" href="https://science.nasa.gov/exoplanets/" target="_blank" rel="noopener noreferrer">NASA · Eksoplanet ↗</a>
        <a class="lesson-link" href="https://www.esa.int/Science_Exploration/Space_Science" target="_blank" rel="noopener noreferrer">ESA · Sains antariksa ↗</a>
        <a class="lesson-link" href="https://www.iau.org/" target="_blank" rel="noopener noreferrer">International Astronomical Union ↗</a>
        <a class="lesson-link" href="/learn">Buka panduan astronomi interaktif →</a>
      </div>
    </section>

    <footer>
      <a href="/">Kembali ke beranda</a>
      <span>Materi pengantar untuk pembelajaran; angka astronomi ditulis sebagai perkiraan.</span>
    </footer>
  </main>
</body>
</html>
"""

GAME_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Misi Rakit Satelit</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: "Segoe UI", sans-serif;
      background: #070b16;
      color: #e8eefb;
    }

    * { box-sizing: border-box; }
    [hidden] { display: none !important; }

    body {
      margin: 0;
      min-height: 100vh;
      background: radial-gradient(ellipse at 48% 20%, #182747 0, #090f20 48%, #070b16 82%);
    }

    .app { width: min(1120px, 100%); margin: 0 auto; padding: 24px; }
    .topbar, .topnav { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
    .topbar { margin-bottom: 24px; }
    .brand { color: #e8eefb; font-weight: 650; text-decoration: none; }
    .topnav { justify-content: flex-end; flex-wrap: wrap; }
    .topnav a { color: #9fcaff; text-decoration: none; }
    .topnav a:hover { color: #fff; text-decoration: underline; }
    .hero, .panel {
      border: 1px solid #293956;
      border-radius: 15px;
      background: #101a2be8;
    }

    .hero { padding: clamp(22px, 4vw, 36px); margin-bottom: 16px; }
    .eyebrow { color: #8dbbfa; font-size: 12px; letter-spacing: .13em; text-transform: uppercase; }
    h1 { margin: 9px 0; font-size: clamp(28px, 5vw, 42px); }
    h2 { margin: 0 0 12px; font-size: 19px; }
    p { color: #bdc9df; line-height: 1.65; }
    .hero p { max-width: 760px; margin-bottom: 0; }
    .steps { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
    .steps span { padding: 6px 10px; border: 1px solid #304463; border-radius: 999px; color: #b7c8e3; font-size: 12px; }

    .game-layout { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(270px, .8fr); gap: 16px; }
    .panel { padding: 18px; }
    .blueprint {
      position: relative;
      min-height: 390px;
      overflow: hidden;
      border: 1px solid #263957;
      border-radius: 12px;
      background:
        linear-gradient(rgba(112, 150, 200, .08) 1px, transparent 1px),
        linear-gradient(90deg, rgba(112, 150, 200, .08) 1px, transparent 1px),
        radial-gradient(ellipse, #132544 0, #08111f 72%);
      background-size: 28px 28px, 28px 28px, auto;
    }

    .blueprint svg { position: absolute; inset: 0; width: 100%; height: 100%; }
    .guide-line { stroke: #6684aa; stroke-width: 3; stroke-dasharray: 8 8; opacity: .65; }
    .outline { fill: #10203a; stroke: #7d9bbf; stroke-width: 3; }
    .slot {
      position: absolute;
      z-index: 1;
      min-height: 66px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 2px;
      padding: 6px;
      border: 1px dashed #7e94b4;
      border-radius: 9px;
      background: #0a1424ed;
      color: #cad7ea;
      font: inherit;
      cursor: pointer;
      transition: border-color .15s, background .15s, transform .15s;
    }

    .slot:hover, .slot:focus-visible { border-color: #9fd0ff; background: #162a48; }
    .slot.installed { border-style: solid; border-color: #65d8a4; background: #103328ed; }
    .slot.wrong { border-color: #ff7777; transform: translateX(4px); }
    .slot-icon { font-size: 20px; line-height: 1; }
    .slot-name { font-size: 11px; text-align: center; }
    .slot-state { color: #95a8c4; font-size: 10px; }
    .slot.installed .slot-state { color: #8be2b8; }
    [data-slot="antenna"] { left: 39%; top: 3%; width: 22%; }
    [data-slot="panel-left"] { left: 1%; top: 39%; width: 23%; }
    [data-slot="core"] { left: 39%; top: 39%; width: 22%; min-height: 90px; }
    [data-slot="panel-right"] { right: 1%; top: 39%; width: 23%; }
    [data-slot="camera"] { left: 25%; bottom: 3%; width: 23%; }
    [data-slot="thruster"] { right: 25%; bottom: 3%; width: 23%; }

    .part-list { display: grid; gap: 9px; }
    .part-card {
      width: 100%;
      display: grid;
      grid-template-columns: 38px 1fr;
      align-items: center;
      gap: 10px;
      padding: 10px;
      border: 1px solid #2b3d5a;
      border-radius: 10px;
      background: #111d31;
      color: #e8eefb;
      text-align: left;
      font: inherit;
      cursor: grab;
    }

    .part-card:hover, .part-card.selected { border-color: #83baff; background: #182b47; }
    .part-card.assembled { border-color: #397f61; background: #102a24; color: #a7e6c6; cursor: default; }
    .part-card:disabled { opacity: 1; }
    .part-icon { font-size: 25px; text-align: center; }
    .part-name { display: block; font-size: 13px; font-weight: 600; }
    .part-description { display: block; margin-top: 3px; color: #9aabc5; font-size: 11px; line-height: 1.4; }

    .feedback { min-height: 42px; margin: 14px 0 8px; color: #c2d2e9; font-size: 13px; line-height: 1.5; }
    .progress-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 12px; color: #a9bad3; }
    .progress-track { height: 8px; margin-top: 7px; overflow: hidden; border-radius: 99px; background: #25334b; }
    .progress-fill { width: 0; height: 100%; border-radius: inherit; background: linear-gradient(90deg, #5ca9ff, #65dfa9); transition: width .25s; }
    button:focus-visible, a:focus-visible { outline: 2px solid #8cc6ff; outline-offset: 3px; }
    .launch-row { display: flex; justify-content: flex-end; margin-top: 14px; }
    .action-button {
      padding: 10px 16px;
      border: 1px solid #3c78ac;
      border-radius: 9px;
      background: #1b4c78;
      color: white;
      font: inherit;
      font-weight: 600;
      cursor: pointer;
    }

    .action-button:hover:not(:disabled) { background: #28699e; }
    .action-button:disabled { border-color: #39465b; background: #252f40; color: #8491a6; cursor: not-allowed; }
    .flight-panel { margin-top: 16px; text-align: center; }
    #flight-canvas { display: block; width: 100%; height: min(55vh, 430px); min-height: 300px; border: 1px solid #263957; border-radius: 12px; background: #050b18; }
    .flight-status { min-height: 28px; color: #b7c8e3; }
    .win { margin: 18px auto 0; padding: 20px; border: 1px solid #397f61; border-radius: 12px; background: #102a24; }
    .win h2 { color: #91e2b9; }
    footer { display: flex; justify-content: space-between; gap: 12px; margin-top: 18px; color: #8e9bb4; font-size: 12px; }
    footer a { color: #9fcaff; text-decoration: none; }

    @media (max-width: 820px) {
      .app { padding: 16px; }
      .topbar { align-items: flex-start; flex-direction: column; }
      .topnav { justify-content: flex-start; }
      .game-layout { grid-template-columns: 1fr; }
      .blueprint { min-height: clamp(300px, 75vw, 390px); }
      .part-list { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      footer { flex-direction: column; }
    }

    @media (max-width: 480px) {
      .part-list { grid-template-columns: 1fr; }
      .slot-name { font-size: 10px; }
      .slot { min-height: 58px; }
      [data-slot="core"] { min-height: 76px; }
      .blueprint { min-height: 290px; }
    }
  </style>
</head>
<body>
  <main class="app">
    <header class="topbar">
      <a class="brand" href="/solar">SOLAR SYSTEM</a>
      <nav class="topnav" aria-label="Navigasi utama">
        <a href="/solar">Visualizer orbit</a>
        <a href="/learn">Panduan astronomi</a>
        <a href="/game">COSMIC QUEST</a>
        <a href="/satellite" aria-current="page">Game rakit satelit</a>
      </nav>
    </header>

    <section class="hero">
      <div class="eyebrow">Misi luar angkasa</div>
      <h1>Rakit satelit dan luncurkan ke orbit</h1>
      <p>Pasang enam komponen ke slot yang cocok. Setelah satelit siap, luncurkan satelit ke orbit Bumi!</p>
      <div class="steps" aria-label="Cara bermain">
        <span>1. Pilih komponen</span>
        <span>2. Pasang di slot yang benar</span>
        <span>3. Luncurkan misi</span>
      </div>
    </section>

    <section id="assembly" class="game-layout" aria-label="Ruang perakitan satelit">
      <div class="panel">
        <h2>Ruang perakitan</h2>
        <p>Klik komponen di rak, lalu klik slot yang sesuai. Kamu juga bisa menyeret komponen ke slotnya.</p>
        <div class="blueprint" id="blueprint">
          <svg viewBox="0 0 600 400" preserveAspectRatio="none" aria-hidden="true">
            <path class="guide-line" d="M300 75 L300 145 M140 195 L238 195 M362 195 L460 195 M275 270 L230 335 M325 270 L370 335"/>
            <rect class="outline" x="238" y="145" width="124" height="126" rx="14"/>
            <path class="guide-line" d="M257 162 H343 M257 252 H343"/>
            <circle cx="300" cy="205" r="20" fill="#152b48" stroke="#7998bc" stroke-width="3"/>
            <circle cx="300" cy="205" r="6" fill="#74baff"/>
            <text x="300" y="229" text-anchor="middle" fill="#b9c9df" font-size="12">SAT-01</text>
            <circle cx="300" cy="75" r="18" fill="none" stroke="#6b85a7" stroke-width="3" stroke-dasharray="5 5"/>
            <rect x="36" y="157" width="104" height="76" rx="6" fill="#101d32" stroke="#6b85a7" stroke-width="3" stroke-dasharray="7 6"/>
            <rect x="460" y="157" width="104" height="76" rx="6" fill="#101d32" stroke="#6b85a7" stroke-width="3" stroke-dasharray="7 6"/>
            <circle cx="230" cy="335" r="16" fill="none" stroke="#6b85a7" stroke-width="3" stroke-dasharray="5 5"/>
            <circle cx="370" cy="335" r="16" fill="none" stroke="#6b85a7" stroke-width="3" stroke-dasharray="5 5"/>
          </svg>
          <button class="slot" type="button" data-slot="antenna" aria-label="Slot antena, kosong">
            <span class="slot-icon">📡</span><span class="slot-name">Antena</span><span class="slot-state">Kosong</span>
          </button>
          <button class="slot" type="button" data-slot="panel-left" aria-label="Slot panel surya kiri, kosong">
            <span class="slot-icon">☀️</span><span class="slot-name">Panel kiri</span><span class="slot-state">Kosong</span>
          </button>
          <button class="slot" type="button" data-slot="core" aria-label="Slot komputer utama, kosong">
            <span class="slot-icon">🛰️</span><span class="slot-name">Komputer utama</span><span class="slot-state">Kosong</span>
          </button>
          <button class="slot" type="button" data-slot="panel-right" aria-label="Slot panel surya kanan, kosong">
            <span class="slot-icon">☀️</span><span class="slot-name">Panel kanan</span><span class="slot-state">Kosong</span>
          </button>
          <button class="slot" type="button" data-slot="camera" aria-label="Slot kamera, kosong">
            <span class="slot-icon">📷</span><span class="slot-name">Kamera</span><span class="slot-state">Kosong</span>
          </button>
          <button class="slot" type="button" data-slot="thruster" aria-label="Slot pendorong, kosong">
            <span class="slot-icon">🚀</span><span class="slot-name">Pendorong</span><span class="slot-state">Kosong</span>
          </button>
        </div>
      </div>

      <aside class="panel">
        <h2>Rak komponen</h2>
        <div class="part-list" id="part-list"></div>
        <p id="feedback" class="feedback" aria-live="polite">Pilih komponen untuk mulai merakit satelit.</p>
        <div class="progress-row">
          <span>Progres perakitan</span><span id="progress-label">0 / 6</span>
        </div>
        <div class="progress-track" role="progressbar" aria-label="Progres perakitan" aria-valuemin="0" aria-valuemax="6" aria-valuenow="0">
          <div class="progress-fill" id="progress-fill"></div>
        </div>
        <div class="launch-row">
          <button class="action-button" id="launch" type="button" disabled>Luncurkan misi</button>
        </div>
      </aside>
    </section>

    <section class="panel flight-panel" id="flight-panel" hidden aria-label="Peluncuran satelit">
      <h2 id="flight-title">Misi diluncurkan!</h2>
      <p class="flight-status" id="flight-status" aria-live="polite">Satelit bersiap memasuki orbit Bumi!</p>
      <canvas id="flight-canvas" aria-label="Animasi satelit melesat ke orbit"></canvas>
      <div class="win" id="win" hidden>
        <h2>Misi berhasil!</h2>
        <p>Satelit berhasil masuk ke orbit dan siap menjalankan misinya.</p>
        <button class="action-button" id="restart" type="button">Rakit lagi</button>
      </div>
    </section>

    <footer>
      <a href="/solar">Kembali ke visualizer orbit</a>
      <span>Game arcade fiksi untuk belajar sambil bermain. By AlifFirstzy</span>
    </footer>
  </main>
  <script>
    const parts = [
      { id: "core", name: "Komputer utama", icon: "🛰️", description: "Otak satelit untuk mengatur misi." },
      { id: "panel-left", name: "Panel surya kiri", icon: "☀️", description: "Mengubah cahaya Matahari menjadi listrik." },
      { id: "panel-right", name: "Panel surya kanan", icon: "☀️", description: "Pasangkan di sisi kanan satelit." },
      { id: "antenna", name: "Antena komunikasi", icon: "📡", description: "Mengirim data ke Bumi." },
      { id: "camera", name: "Kamera pengamat", icon: "📷", description: "Mengambil gambar Bumi dan antariksa." },
      { id: "thruster", name: "Pendorong", icon: "🚀", description: "Memberi dorongan untuk manuver." }
    ];

    const installed = new Set();
    const partList = document.getElementById("part-list");
    const feedback = document.getElementById("feedback");
    const launchButton = document.getElementById("launch");
    const progressLabel = document.getElementById("progress-label");
    const progressFill = document.getElementById("progress-fill");
    const progressBar = document.querySelector('[role="progressbar"]');
    let selectedPart = null;

    function selectPart(partId) {
      if (installed.has(partId)) return;
      selectedPart = partId;
      document.querySelectorAll(".part-card").forEach(card => {
        card.classList.toggle("selected", card.dataset.part === partId);
      });
      const part = parts.find(item => item.id === partId);
      feedback.textContent = `${part.name} dipilih. Sekarang klik slot yang cocok, atau seret ke slot itu.`;
    }

    function installPart(slotId, partId) {
      if (!partId) {
        feedback.textContent = "Pilih komponen dari rak terlebih dahulu.";
        return;
      }
      const part = parts.find(item => item.id === partId);
      if (slotId !== partId) {
        feedback.textContent = `${part.name} tidak cocok di slot ini. Coba slot yang namanya sesuai.`;
        const wrongSlot = document.querySelector(`[data-slot="${slotId}"]`);
        wrongSlot.classList.add("wrong");
        window.setTimeout(() => wrongSlot.classList.remove("wrong"), 450);
        return;
      }

      installed.add(partId);
      const slot = document.querySelector(`[data-slot="${slotId}"]`);
      slot.classList.add("installed");
      slot.querySelector(".slot-state").textContent = "Terpasang";
      slot.setAttribute("aria-label", `Slot ${part.name}, terpasang`);
      const card = document.querySelector(`[data-part="${partId}"]`);
      card.classList.remove("selected");
      card.classList.add("assembled");
      card.disabled = true;
      card.querySelector(".part-description").textContent = "Berhasil dipasang!";
      selectedPart = null;

      const count = installed.size;
      progressLabel.textContent = `${count} / ${parts.length}`;
      progressFill.style.width = `${count / parts.length * 100}%`;
      progressBar.setAttribute("aria-valuenow", String(count));
      if (count === parts.length) {
        feedback.textContent = "Satelit lengkap! Siap meluncurkan satelit ke orbit.";
        launchButton.disabled = false;
      } else {
        feedback.textContent = `${part.name} terpasang. Pilih komponen berikutnya.`;
      }
    }

    for (const part of parts) {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "part-card";
      card.draggable = true;
      card.dataset.part = part.id;
      card.setAttribute("aria-label", `${part.name}. Klik untuk memilih atau seret ke slot.`);
      card.innerHTML = `<span class="part-icon">${part.icon}</span><span><span class="part-name">${part.name}</span><span class="part-description">${part.description}</span></span>`;
      card.addEventListener("click", () => selectPart(part.id));
      card.addEventListener("dragstart", event => {
        event.dataTransfer.setData("text/plain", part.id);
        event.dataTransfer.effectAllowed = "move";
        selectPart(part.id);
      });
      partList.appendChild(card);
    }

    document.querySelectorAll(".slot").forEach(slot => {
      slot.addEventListener("click", () => installPart(slot.dataset.slot, selectedPart));
      slot.addEventListener("dragover", event => event.preventDefault());
      slot.addEventListener("drop", event => {
        event.preventDefault();
        installPart(slot.dataset.slot, event.dataTransfer.getData("text/plain"));
      });
    });

    const assembly = document.getElementById("assembly");
    const flightPanel = document.getElementById("flight-panel");
    const flightCanvas = document.getElementById("flight-canvas");
    const context = flightCanvas.getContext("2d");
    const winPanel = document.getElementById("win");
    let canvasWidth = 0;
    let canvasHeight = 0;
    let stars = [];
    let launchStarted = 0;

    function resizeFlightCanvas() {
      const rect = flightCanvas.getBoundingClientRect();
      const pixelRatio = window.devicePixelRatio || 1;
      canvasWidth = rect.width;
      canvasHeight = rect.height;
      flightCanvas.width = Math.round(canvasWidth * pixelRatio);
      flightCanvas.height = Math.round(canvasHeight * pixelRatio);
      context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
      stars = Array.from({ length: 130 }, () => ({
        x: Math.random() * canvasWidth,
        y: Math.random() * canvasHeight,
        radius: Math.random() * 1.4 + 0.3,
        alpha: Math.random() * 0.7 + 0.2
      }));
    }

    function drawSatellite(x, y) {
      context.save();
      context.translate(x, y);
      context.rotate(-0.2);
      context.fillStyle = "#d5e5f7";
      context.fillRect(-10, -9, 20, 18);
      context.fillStyle = "#3d8bd2";
      context.fillRect(-35, -7, 23, 14);
      context.fillRect(12, -7, 23, 14);
      context.strokeStyle = "#9bcaff";
      context.lineWidth = 1;
      for (let xPanel of [-30, -22, -14, 17, 25, 33]) {
        context.beginPath();
        context.moveTo(xPanel, -7);
        context.lineTo(xPanel, 7);
        context.stroke();
      }
      context.restore();
    }

    function animateLaunch(now) {
      const progress = Math.min((now - launchStarted) / 6500, 1);
      const cx = canvasWidth * 0.17;
      const cy = canvasHeight * 0.72;
      const radius = Math.min(canvasHeight * 0.19, 74);

      context.clearRect(0, 0, canvasWidth, canvasHeight);
      context.fillStyle = "#050b18";
      context.fillRect(0, 0, canvasWidth, canvasHeight);
      for (const star of stars) {
        context.beginPath();
        context.fillStyle = `rgba(218,230,255,${star.alpha})`;
        context.arc(star.x, star.y, star.radius, 0, Math.PI * 2);
        context.fill();
      }

      const planetGradient = context.createRadialGradient(cx - radius * 0.35, cy - radius * 0.4, 2, cx, cy, radius);
      planetGradient.addColorStop(0, "#75c9e8");
      planetGradient.addColorStop(1, "#164379");
      context.fillStyle = planetGradient;
      context.beginPath();
      context.arc(cx, cy, radius, 0, Math.PI * 2);
      context.fill();
      context.fillStyle = "#a9d8a4";
      context.beginPath();
      context.ellipse(cx + 18, cy - 15, 16, 8, -0.5, 0, Math.PI * 2);
      context.ellipse(cx - 22, cy + 14, 12, 6, 0.4, 0, Math.PI * 2);
      context.fill();

      const startX = cx + radius + 16;
      const startY = cy - 20;
      const satelliteX = startX + (canvasWidth + 40 - startX) * progress;
      const satelliteY = startY - (startY - canvasHeight * 0.12) * progress - Math.sin(progress * Math.PI) * canvasHeight * 0.18;

      context.beginPath();
      context.moveTo(startX, startY);
      context.quadraticCurveTo(canvasWidth * 0.56, canvasHeight * 0.04, satelliteX, satelliteY);
      context.strokeStyle = "rgba(105, 194, 255, 0.5)";
      context.lineWidth = 3;
      context.stroke();
      drawSatellite(satelliteX, satelliteY);

      context.fillStyle = "#dce8f8";
      context.font = "13px Segoe UI, sans-serif";
      context.fillText("Bumi", cx - 15, cy + radius + 22);
      context.fillText("Satelit", satelliteX - 23, satelliteY - 28);
      document.getElementById("flight-status").textContent =
        progress < 1 ? `Satelit menuju orbit... ${Math.round(progress * 100)}%` : "Satelit berhasil masuk ke orbit Bumi!";

      if (progress < 1) {
        requestAnimationFrame(animateLaunch);
      } else {
        winPanel.hidden = false;
      }
    }

    launchButton.addEventListener("click", () => {
      if (installed.size !== parts.length) return;
      assembly.hidden = true;
      flightPanel.hidden = false;
      document.getElementById("flight-title").textContent = "Satelit berhasil masuk orbit!";
      resizeFlightCanvas();
      launchStarted = performance.now();
      requestAnimationFrame(animateLaunch);
    });

    document.getElementById("restart").addEventListener("click", () => {
      installed.clear();
      selectedPart = null;
      document.querySelectorAll(".slot").forEach(slot => {
        slot.classList.remove("installed", "wrong");
        slot.querySelector(".slot-state").textContent = "Kosong";
        slot.setAttribute("aria-label", `Slot ${slot.querySelector(".slot-name").textContent}, kosong`);
      });
      document.querySelectorAll(".part-card").forEach(card => {
        card.disabled = false;
        card.classList.remove("assembled", "selected");
        const part = parts.find(item => item.id === card.dataset.part);
        card.querySelector(".part-description").textContent = part.description;
      });
      progressLabel.textContent = `0 / ${parts.length}`;
      progressFill.style.width = "0%";
      progressBar.setAttribute("aria-valuenow", "0");
      launchButton.disabled = true;
      feedback.textContent = "Pilih komponen untuk mulai merakit satelit.";
      winPanel.hidden = true;
      flightPanel.hidden = true;
      assembly.hidden = false;
    });
    const ambientButton = document.createElement("button");
    ambientButton.type = "button";
    ambientButton.id = "ambient-sound";
    ambientButton.setAttribute("aria-label", "Aktifkan backsound");
    ambientButton.title = "Aktifkan backsound";
    ambientButton.textContent = "🔇";
    ambientButton.style.cssText = "position:fixed;right:18px;bottom:18px;z-index:1000;width:48px;height:48px;padding:0;border-radius:50%;font-size:22px;border:1px solid #526b8e;background:#17243a;color:#fff;box-shadow:0 8px 24px #0008;cursor:pointer;";
    document.body.appendChild(ambientButton);
    let ambientContext=null, ambientGain=null, ambientPlaying=false;
    function createAmbientSound() {
      ambientContext = new (window.AudioContext || window.webkitAudioContext)();
      ambientGain = ambientContext.createGain();
      ambientGain.gain.value = 0;
      const filter = ambientContext.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 820;
      ambientGain.connect(filter);
      filter.connect(ambientContext.destination);
      const echo = ambientContext.createDelay(2);
      const feedback = ambientContext.createGain();
      const echoGain = ambientContext.createGain();
      echo.delayTime.value = .75;
      feedback.gain.value = .2;
      echoGain.gain.value = .18;
      filter.connect(echo);
      echo.connect(feedback);
      feedback.connect(echo);
      echo.connect(echoGain);
      echoGain.connect(ambientContext.destination);
      [55,82.41,110,164.81,220].forEach((frequency,index)=>{
        const oscillator = ambientContext.createOscillator();
        const voiceGain = ambientContext.createGain();
        oscillator.type = index===0||index===2?"sine":"triangle";
        oscillator.frequency.value = frequency;
        oscillator.detune.value = [-3,4,0,-4,3][index];
        voiceGain.gain.value = index===0?.34:.22;
        oscillator.connect(voiceGain);
        voiceGain.connect(ambientGain);
        oscillator.start();
      });
      const lfo = ambientContext.createOscillator();
      const lfoGain = ambientContext.createGain();
      lfo.frequency.value = 0.08;
      lfoGain.gain.value = 130;
      lfo.connect(lfoGain);
      lfoGain.connect(filter.frequency);
      lfo.start();
    }
    ambientButton.addEventListener("click", async ()=>{
      if(!ambientContext) createAmbientSound();
      await ambientContext.resume();
      ambientPlaying=!ambientPlaying;
      const now=ambientContext.currentTime;
      ambientGain.gain.cancelScheduledValues(now);
      ambientGain.gain.setValueAtTime(ambientGain.gain.value,now);
      ambientGain.gain.linearRampToValueAtTime(ambientPlaying?.18:0,now+.8);
      ambientButton.textContent=ambientPlaying?"🔊":"🔇";
      ambientButton.setAttribute("aria-label",ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound");
      ambientButton.title=ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound";
      localStorage.setItem("astronomyAmbientEnabled",ambientPlaying?"true":"false");
    });
  </script>
</body>
</html>
"""


GALAXY_STRIKE_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Galaxy Strike · Space Shooter</title>
  <style>
    :root { color-scheme: dark; font-family: "Segoe UI", sans-serif; background: #050815; color: #e8f2ff; }
    * { box-sizing: border-box; }
    body { min-height: 100vh; margin: 0; background: radial-gradient(ellipse at 50% 0, #142954 0, #080d20 43%, #040610 100%); }
    button { min-height: 42px; padding: 9px 16px; border: 1px solid #3e74a8; border-radius: 10px; background: #122a49; color: #eaf5ff; font: 700 13px "Segoe UI", sans-serif; cursor: pointer; transition: .15s ease; }
    button:hover { transform: translateY(-1px); border-color: #69c9ff; background: #1b4168; }
    button:focus-visible, a:focus-visible { outline: 2px solid #8ce7ff; outline-offset: 3px; }
    .hunter { width: min(1120px, 100%); margin: auto; padding: 22px; }
    .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
    .brand { color: #eaf5ff; font-size: 13px; font-weight: 850; letter-spacing: .14em; text-decoration: none; }
    .brand span { display: block; margin-top: 3px; color: #65d8ff; font-size: 9px; letter-spacing: .22em; }
    .head-links { display: flex; flex-wrap: wrap; gap: 8px; }
    .head-links a { padding: 9px 12px; border: 1px solid #294363; border-radius: 9px; background: #0c1930; color: #bddcff; font-size: 12px; text-decoration: none; }
    .intro { display: flex; align-items: end; justify-content: space-between; gap: 12px; margin: 18px 2px 12px; }
    .eyebrow { color: #75ddff; font-size: 10px; font-weight: 800; letter-spacing: .18em; }
    h1 { margin: 5px 0; font-size: clamp(24px, 4vw, 36px); letter-spacing: .04em; }
    .intro p, .help { margin: 0; color: #a7bbd7; font-size: 12px; line-height: 1.55; }
    .shell { overflow: hidden; border: 1px solid #244c78; border-radius: 16px; background: #060c1c; box-shadow: 0 18px 60px #0009, 0 0 35px #1266a322; }
    .hud { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 18px; padding: 11px 15px; border-bottom: 1px solid #1b3455; background: #0b1528; }
    .stat { color: #96acc9; font-size: 10px; letter-spacing: .12em; text-transform: uppercase; }
    .stat strong { display: block; margin-top: 3px; color: #f0f7ff; font-size: 16px; letter-spacing: .03em; }
    .game-wrap { position: relative; width: 100%; aspect-ratio: 16 / 9; background: #050816; }
    canvas { display: block; width: 100%; height: 100%; touch-action: none; }
    .overlay { position: absolute; inset: 0; display: grid; place-items: center; padding: 20px; background: #030816c9; text-align: center; backdrop-filter: blur(4px); }
    .overlay[hidden] { display: none; }
    .overlay-card { width: min(490px, 100%); padding: 24px; border: 1px solid #3574aa; border-radius: 16px; background: linear-gradient(145deg, #102343f2, #0a1225f5); box-shadow: 0 12px 50px #0009; }
    .overlay-card h2 { margin: 5px 0 7px; color: #f0f8ff; font-size: clamp(23px, 4vw, 34px); letter-spacing: .1em; }
    .overlay-card p { margin: 8px 0 16px; color: #b7c8e0; font-size: 13px; line-height: 1.6; }
    .overlay-actions { display: flex; justify-content: center; flex-wrap: wrap; gap: 9px; }
    .primary { border-color: #4ec7fa; background: linear-gradient(135deg, #126aa0, #164b8e); }
    .controls { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 14px; border-top: 1px solid #1b3455; background: #091326; }
    .controls p { margin: 0; color: #91a7c5; font-size: 11px; line-height: 1.5; }
    .control-buttons { display: flex; gap: 8px; }
    .control-buttons button { min-width: 54px; user-select: none; touch-action: none; }
    .mobile-controls { display: none; grid-template-columns: repeat(3, 56px); grid-template-rows: repeat(2, 42px); gap: 8px; justify-content: center; padding: 10px; border-top: 1px solid #1b3455; }
    .mobile-controls button { width: 56px; min-height: 42px; padding: 4px; font-size: 18px; touch-action: none; user-select: none; }
    .mobile-controls [data-hold="up"] { grid-column: 2; grid-row: 1; }
    .mobile-controls [data-hold="left"] { grid-column: 1; grid-row: 2; }
    .mobile-controls [data-hold="down"] { grid-column: 2; grid-row: 2; }
    .mobile-controls [data-hold="right"] { grid-column: 3; grid-row: 2; }
    .ultimate-button { border-color: #eab744 !important; background: #503b12 !important; color: #fff0b0 !important; }
    .help { margin: 11px 2px; }
    @media (max-width: 700px) {
      .hunter { padding: 13px; }
      .intro { align-items: flex-start; flex-direction: column; }
      .controls { align-items: flex-start; flex-direction: column; }
      .mobile-controls { display: grid; }
      .control-buttons [data-hold] { display: none; }
      .head { align-items: flex-start; flex-direction: column; }
      .game-wrap { min-height: 260px; }
    }
  </style>
</head>
<body>
  <main class="hunter">
    <header class="head">
      <a class="brand" href="/">GALAXY STRIKE<span>ARCADE FLIGHT DIVISION</span></a>
      <nav class="head-links" aria-label="Navigasi"><a href="/game">Cosmic Quest</a><a href="/">Beranda</a></nav>
    </header>
    <section class="intro">
      <div><div class="eyebrow">2D SPACE SHOOTER</div><h1>Galaxy Strike</h1><p>Masuk ke kokpit dan bertahan dari gelombang alien antariksa.</p></div>
      <button id="music-toggle" type="button" aria-pressed="true">♫ Musik: ON</button>
    </section>
    <section class="shell" aria-label="Game Galaxy Strike">
      <div class="hud" aria-live="polite">
        <div class="stat">Skor<strong id="score">0</strong></div>
        <div class="stat">Level<strong id="level">1</strong></div>
        <div class="stat">Nyawa<strong id="lives">♥ ♥ ♥</strong></div>
        <div class="stat">Power-up<strong id="power">—</strong></div>
        <div class="stat">Ulti Solar<strong id="ultimate-status">Siap · X</strong></div>
        <div class="stat">Musuh<strong id="enemy-count">0</strong></div>
      </div>
      <div class="game-wrap">
        <canvas id="game" aria-label="Arena game Galaxy Strike" tabindex="0"></canvas>
        <div class="overlay" id="overlay" aria-live="polite">
          <div class="overlay-card">
            <div class="eyebrow">GALAXY STRIKE</div>
            <h2 id="overlay-title">GALAXY STRIKE</h2>
            <p id="overlay-copy">Hancurkan armada alien, ambil power-up, dan hadapi boss setiap lima level.</p>
            <div class="overlay-actions" id="overlay-actions"><button class="primary" data-game-action="start">Mulai misi</button></div>
          </div>
        </div>
      </div>
      <div class="controls">
        <p>Gerak: ← ↑ ↓ → atau W / A / S / D · Tembak otomatis · Ulti: X · Jeda: P / Esc</p>
        <div class="control-buttons"><button type="button" data-hold="left" aria-label="Gerak ke kiri">←</button><button type="button" data-hold="up" aria-label="Gerak ke atas">↑</button><button type="button" data-hold="down" aria-label="Gerak ke bawah">↓</button><button type="button" data-hold="right" aria-label="Gerak ke kanan">→</button><button type="button" class="ultimate-button" id="ultimate-button" disabled>☀ ULTI (X)</button><button type="button" id="pause-button">Ⅱ Jeda</button></div>
      </div>
      <div class="mobile-controls"><button type="button" data-hold="up" aria-label="Gerak ke atas">↑</button><button type="button" data-hold="left" aria-label="Gerak ke kiri">←</button><button type="button" data-hold="down" aria-label="Gerak ke bawah">↓</button><button type="button" data-hold="right" aria-label="Gerak ke kanan">→</button></div>
    </section>
    <p class="help">Laser ganda, shield, dan rapid fire akan muncul sebagai power-up. Ulti Solar membunuh musuh biasa sekali kena, tetapi boss tetap perlu banyak tembakan. Efek ulti berlangsung 30 detik dengan cooldown 60 detik.</p>
  </main>
  <script>
    (() => {
      const canvas = document.getElementById("game");
      const ctx = canvas.getContext("2d");
      const overlay = document.getElementById("overlay");
      const overlayTitle = document.getElementById("overlay-title");
      const overlayCopy = document.getElementById("overlay-copy");
      const overlayActions = document.getElementById("overlay-actions");
      const keys = new Set();
      const held = {left:false,right:false,up:false,down:false};
      const W = 960, H = 540;
      let mode = "menu", score = 0, level = 1, lives = 3, kills = 0, nextLevelScore = 120;
      let player, shots = [], enemies = [], enemyShots = [], particles = [], drops = [], stars = [];
      let spawnClock = 0, fireClock = 0, lastTime = 0, frame = 0, boss = null, bossPending = false;
      let dualTime = 0, shieldTime = 0, rapidTime = 0, invulnerable = 0, ultimateTime = 0, ultimateCooldown = 0;
      let audio = null, musicTimer = null, musicIndex = 0, musicOn = true, soundOn = true, musicMaster = null;
      const musicNotes = [293.66,349.23,440,523.25,440,349.23,261.63,293.66,349.23,466.16,523.25,466.16,392,349.23,293.66,261.63];
      const bassNotes = [73.42,58.27,65.41,55];
      function resize() {
        const rect = canvas.getBoundingClientRect();
        const ratio = window.devicePixelRatio || 1;
        canvas.width = Math.max(1, Math.round(rect.width * ratio));
        canvas.height = Math.max(1, Math.round(rect.height * ratio));
        ctx.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
      }
      function makeStars() {
        stars = Array.from({length:115}, () => ({x:Math.random()*W,y:Math.random()*H,z:.3+Math.random()*1.7,size:.5+Math.random()*1.6}));
      }
      function resetGame() {
        score=0; level=1; lives=3; kills=0; nextLevelScore=120; spawnClock=.5; fireClock=0; boss=null; bossPending=false;
        shots=[]; enemies=[]; enemyShots=[]; particles=[]; drops=[];
        dualTime=0; shieldTime=0; rapidTime=0; invulnerable=1.5; ultimateTime=0; ultimateCooldown=0;
        player={x:W/2,y:H-62,speed:390};
        updateHud();
      }
      function showOverlay(title, copy, buttons) {
        overlayTitle.textContent=title;
        overlayCopy.textContent=copy;
        overlayActions.innerHTML=buttons;
        overlay.hidden=false;
      }
      function startGame() {
        resumeAudio();
        resetGame(); mode="playing"; overlay.hidden=true; canvas.focus(); updateHud();
        if(musicOn) startMusic();
        document.getElementById("pause-button").textContent="Ⅱ Jeda";
        updateHud();
      }
      function pauseGame() {
        if(mode!=="playing")return;
        mode="paused";
        showOverlay("MISI DIJEDA","Armada menunggu perintahmu.",'<button class="primary" data-game-action="resume">Lanjutkan</button><button data-game-action="menu">Menu utama</button>');
        document.getElementById("pause-button").textContent="▶ Lanjut";
        updateHud();
      }
      function resumeGame() {
        if(mode!=="paused")return;
        mode="playing"; overlay.hidden=true; lastTime=performance.now();
        document.getElementById("pause-button").textContent="Ⅱ Jeda";
        updateHud();
      }
      function endGame() {
        mode="gameover";
        showOverlay("GAME OVER",`Skor akhir: ${score} · Level ${level}. Siap untuk serangan berikutnya?`,'<button class="primary" data-game-action="start">Main lagi</button><button data-game-action="menu">Menu utama</button>');
        document.getElementById("pause-button").textContent="Ⅱ Jeda";
      }
      function mainMenu() {
        mode="menu"; stopMusic();
        showOverlay("GALAXY STRIKE","Hancurkan armada alien, ambil power-up, dan hadapi boss setiap lima level.",'<button class="primary" data-game-action="start">Mulai misi</button>');
        updateHud();
      }
      function resumeAudio() {
        if(!audio) audio=new (window.AudioContext||window.webkitAudioContext)();
        if(audio.state==="suspended") audio.resume();
      }
      function tone(frequency,duration,type="sine",volume=.035,slide=0) {
        if(!soundOn)return;
        resumeAudio();
        const osc=audio.createOscillator(), gain=audio.createGain(), now=audio.currentTime;
        osc.type=type; osc.frequency.setValueAtTime(frequency,now);
        if(slide)osc.frequency.exponentialRampToValueAtTime(Math.max(30,frequency+slide),now+duration);
        gain.gain.setValueAtTime(volume,now); gain.gain.exponentialRampToValueAtTime(.001,now+duration);
        osc.connect(gain); gain.connect(audio.destination); osc.start(now); osc.stop(now+duration);
      }
      function startMusic() {
        if(!audio||musicTimer||!musicOn)return;
        musicMaster=audio.createGain();
        musicMaster.gain.setValueAtTime(.72,audio.currentTime);
        musicMaster.connect(audio.destination);
        const playNote=(frequency,duration,type,volume)=>{
          const oscillator=audio.createOscillator(), filter=audio.createBiquadFilter(), gain=audio.createGain(), now=audio.currentTime;
          oscillator.type=type;
          oscillator.frequency.setValueAtTime(frequency,now);
          filter.type="lowpass";
          filter.frequency.setValueAtTime(type==="sawtooth"?1250:1900,now);
          gain.gain.setValueAtTime(.0001,now);
          gain.gain.linearRampToValueAtTime(volume,now+.025);
          gain.gain.exponentialRampToValueAtTime(.0001,now+duration);
          oscillator.connect(filter); filter.connect(gain); gain.connect(musicMaster);
          oscillator.start(now); oscillator.stop(now+duration+.02);
        };
        const tick=()=>{
          const step=musicIndex++;
          const note=musicNotes[step%musicNotes.length];
          playNote(note,.24,"sawtooth",.075);
          playNote(note/2,.28,"triangle",.045);
          if(step%4===0){
            playNote(bassNotes[Math.floor(step/4)%bassNotes.length],.82,"triangle",.14);
            playNote(48,.14,"square",.035);
          }else if(step%2===0){
            playNote(110,.08,"square",.022);
          }
        };
        tick(); musicTimer=setInterval(tick,240);
      }
      function stopMusic() {
        if(musicTimer){clearInterval(musicTimer);musicTimer=null;}
        if(musicMaster&&audio){
          const master=musicMaster;
          musicMaster=null;
          master.gain.setTargetAtTime(.0001,audio.currentTime,.06);
          setTimeout(()=>master.disconnect(),300);
        }
      }
      function setMusic(enabled) {
        musicOn=enabled;
        const button=document.getElementById("music-toggle");
        button.textContent=musicOn?"♫ Musik: ON":"♫ Musik: OFF";
        button.setAttribute("aria-pressed",String(musicOn));
        if(musicOn&&mode==="playing"){resumeAudio();startMusic();}else stopMusic();
      }
      function updateHud() {
        document.getElementById("score").textContent=String(score);
        document.getElementById("level").textContent=String(level);
        document.getElementById("lives").textContent=lives>0?"♥ ".repeat(lives).trim():"0";
        const active=[];
        if(dualTime>0)active.push("Ganda");
        if(shieldTime>0)active.push("Shield");
        if(rapidTime>0)active.push("Rapid");
        document.getElementById("power").textContent=active.length?active.join(" · "):"—";
        document.getElementById("enemy-count").textContent=String(enemies.length+(boss?1:0));
        const status=ultimateTime>0?`Solar ${Math.ceil(ultimateTime)}s`:ultimateCooldown>0?`CD ${Math.ceil(ultimateCooldown)}s`:"Siap · X";
        document.getElementById("ultimate-status").textContent=status;
        const button=document.getElementById("ultimate-button");
        button.textContent=ultimateTime>0?`☀ Solar ${Math.ceil(ultimateTime)}s`:ultimateCooldown>0?`☀ CD ${Math.ceil(ultimateCooldown)}s`:"☀ ULTI (X)";
        button.disabled=mode!=="playing"||ultimateCooldown>0;
      }
      function activateUltimate() {
        if(mode!=="playing"||ultimateCooldown>0)return;
        ultimateTime=30; ultimateCooldown=60;
        burst(player.x,player.y,"#ffd34e",60); tone(180,.7,"sawtooth",.1,900);
        updateHud();
      }
      function burst(x,y,color,count=14) {
        for(let i=0;i<count;i++){
          const angle=Math.random()*Math.PI*2,speed=45+Math.random()*210;
          particles.push({x,y,vx:Math.cos(angle)*speed,vy:Math.sin(angle)*speed,life:.35+Math.random()*.55,max:.9,size:2+Math.random()*4,color});
        }
      }
      function spawnEnemy() {
        const size=15+Math.random()*8;
        enemies.push({x:35+Math.random()*(W-70),y:-28,size,hp:3+Math.floor((level-1)/5),speed:48+level*7+Math.random()*38,phase:Math.random()*6.28,drift:(Math.random()-.5)*95,color:["#ff668e","#8c7bff","#40e1c2","#ffb14d"][Math.floor(Math.random()*4)]});
      }
      function spawnBoss() {
        boss={x:W/2,y:80,hp:80+level*16,maxHp:80+level*16,phase:0,shot:1.2,dir:1};
        burst(W/2,80,"#ff4a92",45); tone(180,.6,"sawtooth",.08,-90);
      }
      function dropPower(x,y,type) { drops.push({x,y,type,speed:95,phase:Math.random()*6.28}); }
      function damagePlayer() {
        if(invulnerable>0||mode!=="playing")return;
        lives--; invulnerable=1.25; burst(player.x,player.y,"#69cfff",22); tone(140,.32,"sawtooth",.07,-85);
        if(lives<=0){lives=0;updateHud();endGame();return;}
        updateHud();
      }
      function levelUp() {
        level++; nextLevelScore+=120;
        if(level%5===0)bossPending=true;
        tone(520,.25,"triangle",.055,260);
        burst(player.x,player.y-15,"#68eaff",24);
      }
      function hitEnemy(enemy, damage) {
        enemy.hp-=damage;
        if(enemy.hp>0){burst(enemy.x,enemy.y,enemy.color,4);return;}
        score+=10; kills++; burst(enemy.x,enemy.y,enemy.color,17); tone(220,.15,"square",.025,260);
        if(Math.random()<.14)dropPower(enemy.x,enemy.y,["dual","shield","rapid"][Math.floor(Math.random()*3)]);
        while(score>=nextLevelScore)levelUp();
        enemies.splice(enemies.indexOf(enemy),1);
      }
      function hitBoss(damage) {
        if(!boss)return;
        boss.hp-=damage; burst(boss.x+(Math.random()-.5)*70,boss.y+15,"#ff77b5",5);
        if(boss.hp<=0){
          const defeated=boss; boss=null; score+=150; burst(defeated.x,defeated.y,"#ff6cb7",90); tone(100,.65,"sawtooth",.09,600);
          lives=Math.min(5,lives+1); dropPower(W/2,H*.35,"dual");
          while(score>=nextLevelScore)levelUp();
          updateHud();
        }
      }
      function update(dt) {
        frame+=dt;
        for(const star of stars){star.y+=star.z*(28+level*2)*dt;if(star.y>H){star.y=0;star.x=Math.random()*W;}}
        if(mode!=="playing")return;
        invulnerable=Math.max(0,invulnerable-dt);
        dualTime=Math.max(0,dualTime-dt);shieldTime=Math.max(0,shieldTime-dt);rapidTime=Math.max(0,rapidTime-dt);
        ultimateTime=Math.max(0,ultimateTime-dt);ultimateCooldown=Math.max(0,ultimateCooldown-dt);
        const moveX=Number(held.right||keys.has("arrowright")||keys.has("d"))-Number(held.left||keys.has("arrowleft")||keys.has("a"));
        const moveY=Number(held.down||keys.has("arrowdown")||keys.has("s"))-Number(held.up||keys.has("arrowup")||keys.has("w"));
        const moveLength=Math.hypot(moveX,moveY)||1;
        player.x+=moveX/moveLength*player.speed*dt;
        player.y+=moveY/moveLength*player.speed*dt;
        player.x=Math.max(25,Math.min(W-25,player.x));
        player.y=Math.max(48,Math.min(H-35,player.y));
        fireClock-=dt;
        if(fireClock<=0){
          const offsets=dualTime>0?[-13,13]:[0];
          offsets.forEach(offset=>shots.push({x:player.x+offset,y:player.y-24,vy:-600,solar:ultimateTime>0}));
          fireClock=(ultimateTime>0||rapidTime>0)?0.11:0.22;
          tone(ultimateTime>0?240:670,.07,ultimateTime>0?"sawtooth":"square",ultimateTime>0?0.025:0.012,ultimateTime>0?420:-260);
        }
        spawnClock-=dt;
        if(spawnClock<=0&&!boss){
          spawnEnemy();
          spawnClock=Math.max(.24,1.05-level*.052);
        }
        if(bossPending&&!boss){bossPending=false;spawnBoss();}
        for(let i=shots.length-1;i>=0;i--){
          const shot=shots[i];shot.y+=shot.vy*dt;
          if(shot.y<-12){shots.splice(i,1);continue;}
          let hit=false;
          if(boss&&Math.abs(shot.x-boss.x)<67&&Math.abs(shot.y-boss.y)<46){hitBoss(shot.solar?5:1);hit=true;}
          if(!hit){
            for(let j=enemies.length-1;j>=0;j--){
              const enemy=enemies[j];
              if(Math.hypot(shot.x-enemy.x,shot.y-enemy.y)<enemy.size+5){hitEnemy(enemy,shot.solar?enemy.hp:1);hit=true;break;}
            }
          }
          if(hit)shots.splice(i,1);
        }
        for(let i=enemies.length-1;i>=0;i--){
          const enemy=enemies[i];enemy.y+=enemy.speed*dt;enemy.x+=Math.sin(frame*1.6+enemy.phase)*enemy.drift*dt;
          if(Math.hypot(player.x-enemy.x,player.y-enemy.y)<enemy.size+17){enemies.splice(i,1);burst(enemy.x,enemy.y,enemy.color,12);if(shieldTime<=0)damagePlayer();continue;}
          if(enemy.y>H+20){enemies.splice(i,1);}
        }
        if(boss){
          boss.phase+=dt;boss.x+=boss.dir*(100+level*2)*dt;
          if(boss.x<90||boss.x>W-90)boss.dir*=-1;
          boss.shot-=dt;
          if(boss.shot<=0){enemyShots.push({x:boss.x,y:boss.y+28,vx:(player.x-boss.x)*.18,vy:190+level*5});boss.shot=Math.max(.38,1.15-level*.025);}
        }
        for(let i=enemyShots.length-1;i>=0;i--){
          const shot=enemyShots[i];shot.x+=shot.vx*dt;shot.y+=shot.vy*dt;
          if(shot.y>H+10){enemyShots.splice(i,1);continue;}
          if(Math.hypot(shot.x-player.x,shot.y-player.y)<18){enemyShots.splice(i,1);if(shieldTime<=0)damagePlayer();}
        }
        for(let i=drops.length-1;i>=0;i--){
          const item=drops[i];item.y+=item.speed*dt;item.phase+=dt*3;
          if(Math.hypot(item.x-player.x,item.y-player.y)<28){
            if(item.type==="dual")dualTime=12;
            if(item.type==="shield")shieldTime=10;
            if(item.type==="rapid")rapidTime=10;
            burst(item.x,item.y,"#ffe66e",12);tone(460,.25,"sine",.05,360);drops.splice(i,1);updateHud();continue;
          }
          if(item.y>H+20)drops.splice(i,1);
        }
        for(let i=particles.length-1;i>=0;i--){
          const part=particles[i];part.x+=part.vx*dt;part.y+=part.vy*dt;part.vx*=Math.pow(.08,dt);part.vy*=Math.pow(.08,dt);part.life-=dt;
          if(part.life<=0)particles.splice(i,1);
        }
        updateHud();
      }
      function drawShip() {
        if(!player)return;
        if(shieldTime>0){ctx.strokeStyle=`rgba(92,220,255,${.55+.25*Math.sin(frame*8)})`;ctx.lineWidth=3;ctx.beginPath();ctx.arc(player.x,player.y,29,0,Math.PI*2);ctx.stroke();}
        if(ultimateTime>0){ctx.strokeStyle=`rgba(255,205,71,${.5+.35*Math.sin(frame*10)})`;ctx.lineWidth=4;ctx.beginPath();ctx.arc(player.x,player.y,35+Math.sin(frame*6)*3,0,Math.PI*2);ctx.stroke();}
        if(invulnerable>0&&Math.floor(frame*16)%2===0)return;
        ctx.save();ctx.translate(player.x,player.y);
        ctx.shadowBlur=22;ctx.shadowColor="#4bc8ff";
        ctx.fillStyle="#287bc9";ctx.strokeStyle="#a6eaff";ctx.lineWidth=2;
        ctx.beginPath();ctx.moveTo(0,-26);ctx.lineTo(13,-6);ctx.lineTo(29,12);ctx.lineTo(17,15);ctx.lineTo(12,9);ctx.lineTo(8,21);ctx.lineTo(-8,21);ctx.lineTo(-12,9);ctx.lineTo(-17,15);ctx.lineTo(-29,12);ctx.lineTo(-13,-6);ctx.closePath();ctx.fill();ctx.stroke();
        ctx.shadowBlur=8;ctx.fillStyle="#8ff1ff";ctx.beginPath();ctx.ellipse(0,-5,6,11,0,0,Math.PI*2);ctx.fill();
        ctx.fillStyle="#ffcc58";ctx.beginPath();ctx.moveTo(-7,18);ctx.lineTo(0,33+Math.random()*6);ctx.lineTo(7,18);ctx.fill();
        ctx.restore();
      }
      function drawEnemy(enemy) {
        ctx.save();ctx.translate(enemy.x,enemy.y);ctx.shadowBlur=15;ctx.shadowColor=enemy.color;
        ctx.fillStyle=enemy.color;ctx.strokeStyle="#f4fbff";ctx.lineWidth=1.5;
        ctx.beginPath();ctx.ellipse(0,0,enemy.size*1.15,enemy.size*.8,0,0,Math.PI*2);ctx.fill();ctx.stroke();
        ctx.fillStyle="#071020";ctx.beginPath();ctx.ellipse(-enemy.size*.4,-2,3.5,5,0,0,Math.PI*2);ctx.ellipse(enemy.size*.4,-2,3.5,5,0,0,Math.PI*2);ctx.fill();
        ctx.strokeStyle=enemy.color;ctx.lineWidth=3;
        for(let k=-1;k<=1;k+=2){ctx.beginPath();ctx.moveTo(k*enemy.size*.6,5);ctx.lineTo(k*enemy.size*1.15,enemy.size*1.25);ctx.stroke();}
        ctx.restore();
      }
      function draw() {
        ctx.clearRect(0,0,W,H);
        const bg=ctx.createLinearGradient(0,0,0,H);bg.addColorStop(0,"#080f28");bg.addColorStop(.55,"#080b1b");bg.addColorStop(1,"#12091f");ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
        for(const star of stars){ctx.fillStyle=`rgba(179,218,255,${.25+star.z*.35})`;ctx.fillRect(star.x,star.y,star.size,star.size*2.4);}
        ctx.fillStyle="rgba(39,93,163,.08)";ctx.fillRect(0,H-8,W,8);
        for(const shot of shots){
          ctx.shadowBlur=shot.solar?22:14;ctx.shadowColor=shot.solar?"#ff8b21":"#ffe66e";ctx.fillStyle=shot.solar?"#ffad31":"#fff6a6";
          ctx.fillRect(shot.x-(shot.solar?6:2),shot.y-(shot.solar?17:11),shot.solar?12:4,shot.solar?24:16);
          if(shot.solar){ctx.fillStyle="#fff4a8";ctx.beginPath();ctx.arc(shot.x,shot.y,5,0,Math.PI*2);ctx.fill();}
          ctx.shadowBlur=0;
        }
        enemies.forEach(drawEnemy);
        if(boss){
          ctx.save();ctx.translate(boss.x,boss.y);ctx.shadowBlur=28;ctx.shadowColor="#ff3e9c";ctx.fillStyle="#762259";ctx.strokeStyle="#ff83c2";ctx.lineWidth=3;
          ctx.beginPath();ctx.moveTo(-72,-18);ctx.lineTo(-50,-37);ctx.lineTo(-22,-29);ctx.lineTo(0,-42);ctx.lineTo(22,-29);ctx.lineTo(50,-37);ctx.lineTo(72,-18);ctx.lineTo(58,18);ctx.lineTo(31,35);ctx.lineTo(0,25);ctx.lineTo(-31,35);ctx.lineTo(-58,18);ctx.closePath();ctx.fill();ctx.stroke();
          ctx.fillStyle="#ffdf72";ctx.beginPath();ctx.arc(-25,-5,6,0,Math.PI*2);ctx.arc(25,-5,6,0,Math.PI*2);ctx.fill();ctx.restore();
          ctx.fillStyle="#301526";ctx.fillRect(W/2-150,18,300,9);ctx.fillStyle="#ff4f9d";ctx.fillRect(W/2-150,18,300*Math.max(0,boss.hp/boss.maxHp),9);
          ctx.fillStyle="#ffd5eb";ctx.font="bold 11px Segoe UI";ctx.textAlign="center";ctx.fillText(`BOSS · LEVEL ${level}`,W/2,14);
        }
        for(const shot of enemyShots){ctx.fillStyle="#ff69a9";ctx.shadowBlur=12;ctx.shadowColor="#ff3285";ctx.beginPath();ctx.arc(shot.x,shot.y,5,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;}
        for(const item of drops){
          const colors={dual:"#71e6ff",shield:"#7dffb5",rapid:"#ffce63"};ctx.save();ctx.translate(item.x,item.y);ctx.rotate(item.phase);
          ctx.fillStyle=colors[item.type];ctx.shadowBlur=14;ctx.shadowColor=colors[item.type];ctx.fillRect(-10,-10,20,20);ctx.restore();
          ctx.fillStyle="#091322";ctx.font="bold 10px Segoe UI";ctx.textAlign="center";ctx.fillText(item.type==="dual"?"D":item.type==="shield"?"S":"R",item.x,item.y+4);
        }
        for(const part of particles){ctx.globalAlpha=Math.max(0,part.life/part.max);ctx.fillStyle=part.color;ctx.fillRect(part.x,part.y,part.size,part.size);ctx.globalAlpha=1;}
        drawShip();
        if(mode==="menu"){
          ctx.fillStyle="#a9c8ee";ctx.font="bold 22px Segoe UI";ctx.textAlign="center";ctx.fillText("READY FOR LAUNCH",W/2,H*.72);
        }
      }
      function loop(now) {
        const dt=Math.min(.05,(now-lastTime)/1000||0);lastTime=now;update(dt);draw();requestAnimationFrame(loop);
      }
      overlay.addEventListener("click",event=>{
        const button=event.target.closest("[data-game-action]");if(!button)return;
        if(button.dataset.gameAction==="start")startGame();
        else if(button.dataset.gameAction==="resume")resumeGame();
        else if(button.dataset.gameAction==="menu")mainMenu();
      });
      document.getElementById("pause-button").addEventListener("click",()=>mode==="playing"?pauseGame():resumeGame());
      document.getElementById("ultimate-button").addEventListener("click",activateUltimate);
      document.getElementById("music-toggle").addEventListener("click",()=>setMusic(!musicOn));
      window.addEventListener("keydown",event=>{
        const key=event.key.toLowerCase();
        if(["arrowleft","arrowright","arrowup","arrowdown"," "].includes(key))event.preventDefault();
        keys.add(key);
        if((key==="p"||key==="escape")&&mode==="playing")pauseGame();
        else if((key==="p"||key==="escape")&&mode==="paused")resumeGame();
        else if((key==="enter"||key===" ")&&mode==="menu")startGame();
        else if(key==="x"&&!event.repeat)activateUltimate();
      });
      window.addEventListener("keyup",event=>keys.delete(event.key.toLowerCase()));
      window.addEventListener("blur",()=>{keys.clear();held.left=false;held.right=false;held.up=false;held.down=false;if(mode==="playing")pauseGame();});
      document.querySelectorAll("[data-hold]").forEach(button=>{
        const direction=button.dataset.hold;
        button.addEventListener("pointerdown",event=>{event.preventDefault();held[direction]=true;button.setPointerCapture(event.pointerId);});
        ["pointerup","pointercancel","lostpointercapture"].forEach(name=>button.addEventListener(name,()=>{held[direction]=false;}));
      });
      makeStars();resetGame();resize();window.addEventListener("resize",resize);requestAnimationFrame(loop);
    })();
  </script>
</body>
</html>
"""


COSMIC_QUEST_PAGE = r"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>COSMIC QUEST: Space Explorer</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: "Segoe UI", sans-serif;
      background: #070b16;
      color: #e8eefb;
      --panel: #111a2b;
      --line: #273650;
      --muted: #9aa9c5;
      --cyan: #79d6ef;
      --purple: #b995ff;
      --green: #83dfb0;
      --gold: #f3cf83;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background:
        radial-gradient(ellipse at 18% 8%, #18335b 0, transparent 34%),
        radial-gradient(ellipse at 82% 25%, #2c194c 0, transparent 32%),
        #070b16;
    }
    html[data-theme="light"] {
      color-scheme: light;
      --panel: #edf3fa;
      --line: #bccbd9;
      --muted: #617187;
      --cyan: #167899;
      --purple: #7450b3;
      --green: #257a56;
      --gold: #94600b;
      background: #edf3fa;
      color: #1b2940;
    }
    html[data-theme="light"] body {
      background:
        radial-gradient(ellipse at 18% 8%, #cfddf2 0, transparent 34%),
        radial-gradient(ellipse at 82% 25%, #ded3ee 0, transparent 32%),
        #edf3fa;
    }
    html[data-theme="light"] .hero,
    html[data-theme="light"] .panel,
    html[data-theme="light"] .card {
      background: linear-gradient(145deg, #ffffff, #e8eff7);
      box-shadow: 0 8px 28px #3d58751f;
    }
    html[data-theme="light"] .rank-row {
      background: linear-gradient(145deg, #ffffff, #e8eff7);
    }
    html[data-theme="light"] .rank-row.current {
      border-color: #7450b3;
      background: linear-gradient(145deg, #f3efff, #e7defa);
    }
    html[data-theme="light"] .rank-row .gold { color: #704b00; }
    html[data-theme="light"] .brand,
    html[data-theme="light"] h1,
    html[data-theme="light"] h2,
    html[data-theme="light"] h3,
    html[data-theme="light"] strong { color: #1b2940; }
    html[data-theme="light"] p,
    html[data-theme="light"] .map-fact,
    html[data-theme="light"] .feedback,
    html[data-theme="light"] .muted { color: #52647a; }
    html[data-theme="light"] button {
      border-color: #b1bfd0;
      background: #edf3fa;
      color: #1b2940;
    }
    html[data-theme="light"] .topnav .course-link {
      border-color: #b1bfd0;
      background: #edf3fa;
      color: #1b2940;
    }
    html[data-theme="light"] .topnav .course-link:hover { border-color: #7ea3bf; background: #dde9f5; }
    html[data-theme="light"] button:hover:not(:disabled) {
      border-color: #7ea3bf;
      background: #dde9f5;
    }
    html[data-theme="light"] .primary { border-color: #4b92b0; background: #bfe2ef; }
    html[data-theme="light"] .success { border-color: #64a58a; background: #bee2cf; }
    html[data-theme="light"] .briefing { background: #e8e2f3; color: #49366a; }
    html[data-theme="light"] .life-recovery { border-color: #b47a84; background: #f9e5e9; }
    html[data-theme="light"] .life-recovery p { color: #71323f; }
    html[data-theme="light"] .progress { background: #ced8e5; }
    html[data-theme="light"] canvas { background: #dfe8f3; }
    button, input { font: inherit; }
    button {
      border: 1px solid #354968;
      border-radius: 9px;
      padding: 9px 13px;
      background: #1a2840;
      color: #e8eefb;
      cursor: pointer;
      transition: background .15s, border-color .15s, transform .15s;
    }
    button:hover:not(:disabled) { background: #263a5b; border-color: #6288b7; transform: translateY(-1px); }
    button:focus-visible, a:focus-visible, input:focus-visible { outline: 2px solid #79d6ef; outline-offset: 2px; }
    button:disabled { cursor: not-allowed; opacity: .48; }
    a { color: #a7d4ff; }
    .app { width: min(1440px, 100%); min-height: 100vh; margin: auto; padding: 22px; }
    .topbar { display: flex; align-items: center; justify-content: space-between; gap: 18px; margin-bottom: 16px; }
    .brand { color: #e8eefb; font-size: 15px; font-weight: 800; letter-spacing: .12em; text-decoration: none; }
    .brand span { display: block; margin-top: 3px; color: var(--cyan); font-size: 10px; letter-spacing: .2em; }
    .topnav { display: flex; flex-wrap: wrap; gap: 7px; }
    .topnav button { padding: 8px 11px; color: #b9c9df; font-size: 12px; }
    .topnav .course-link {
      padding: 8px 11px;
      border: 1px solid #354968;
      border-radius: 9px;
      background: #1a2840;
      color: #b9c9df;
      font-size: 12px;
      text-decoration: none;
    }
    .topnav .course-link:hover { border-color: #6288b7; background: #263a5b; }
    .topnav button[aria-current="page"] { border-color: #4ea8cc; background: #16344d; color: white; }
    .profile { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 9px 14px; color: var(--muted); font-size: 11px; }
    .profile strong { color: var(--gold); }
    .profile .life-count { color: #ff8291; font-weight: 700; }
    .hero, .panel, .card {
      border: 1px solid var(--line);
      border-radius: 14px;
      background: linear-gradient(145deg, #121e33ed, #0d1525ed);
      box-shadow: 0 10px 35px #02050b40;
    }
    .hero { position: relative; overflow: hidden; min-height: 158px; padding: 24px; }
    .hero:after {
      content: ""; position: absolute; right: 7%; top: -45px; width: 220px; height: 220px;
      border-radius: 50%; background: radial-gradient(circle at 34% 30%, #91d6f5, #3c65a5 48%, #192b52 70%);
      box-shadow: 0 0 55px #639bff80; opacity: .8;
    }
    .hero:before { content: ""; position: absolute; z-index: 1; right: calc(7% + 50px); top: 70px; width: 120px; height: 32px; border: 2px solid #b8c5ed; border-radius: 50%; transform: rotate(-18deg); }
    .eyebrow { color: var(--cyan); font-size: 9px; font-weight: 700; letter-spacing: .12em; text-transform: none; }
    h1 { margin: 8px 0 6px; font-size: clamp(22px, 3vw, 30px); }
    h2 { margin: 0 0 10px; font-size: 17px; }
    h3 { margin: 0 0 6px; font-size: 13px; }
    p { color: #b4c1d6; font-size: 13px; line-height: 1.55; }
    .hero p { max-width: 700px; margin: 0; }
    .hero-copy { position: relative; z-index: 2; max-width: 74%; }
    .hero-actions { display: flex; flex-wrap: wrap; gap: 9px; margin-top: 15px; }
    .primary { border-color: #4ca9ce; background: #155071; }
    .primary:hover:not(:disabled) { background: #1b6b8f; }
    .success { border-color: #438e70; background: #174735; }
    .gold { color: var(--gold); }
    .muted { color: var(--muted); }
    .grid { display: grid; gap: 13px; }
    .stats { grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 14px 0; }
    .stat { padding: 15px; }
    .stat strong { display: block; margin: 4px 0; font-size: 24px; }
    .stat span { color: var(--muted); font-size: 11px; }
    .two-col { grid-template-columns: minmax(0, 1.3fr) minmax(260px, .7fr); }
    .panel { padding: 18px; }
    .progress { height: 8px; overflow: hidden; border-radius: 8px; background: #273650; }
    .progress > i { display: block; height: 100%; border-radius: inherit; background: linear-gradient(90deg, #61c6e7, #a88cff); }
    .world-bars { display: grid; gap: 10px; margin-top: 13px; }
    .world-bar-head { display: flex; justify-content: space-between; margin-bottom: 5px; font-size: 11px; }
    .section-head { display: flex; align-items: end; justify-content: space-between; gap: 12px; margin: 20px 2px 12px; }
    .section-head p { margin: 0; font-size: 12px; }
    .world-group { margin: 20px 0 26px; padding: 18px; }
    .world-title { display: flex; align-items: baseline; gap: 10px; margin-bottom: 11px; }
    .world-title h2 { margin: 0; }
    .world-title span { color: var(--muted); font-size: 11px; }
    .world-group > small { color: var(--muted); font-size: 10px; }
    .level-path { position: relative; width: min(100%, 620px); height: 560px; margin: 18px auto 0; }
    .level-path svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
    .path-line { fill: none; stroke: #34445f; stroke-width: 13; stroke-linecap: round; }
    .path-line.done { stroke: #438e70; }
    .path-node { position: absolute; z-index: 1; display: flex; width: 150px; align-items: center; flex-direction: column; transform: translateX(-50%); }
    .level-node { display: grid; width: 82px; height: 82px; padding: 0; place-items: center; border: 4px solid #40516e; border-radius: 50%; background: linear-gradient(145deg, #253755, #121d32); box-shadow: 0 7px 0 #070d18, 0 10px 24px #0006; color: #d7e4f7; transition: transform .15s, box-shadow .15s; }
    .level-node:hover:not(:disabled) { transform: translateY(-3px) scale(1.05); }
    .level-node.current { border-color: #74d6ef; background: linear-gradient(145deg, #1d7b9b, #174364); box-shadow: 0 7px 0 #0c2940, 0 0 27px #53c7eb70; color: white; }
    .level-node.done { border-color: #68c99b; background: linear-gradient(145deg, #25865d, #15583f); color: white; }
    .level-node.locked { filter: grayscale(.5); opacity: .56; }
    .level-node .node-symbol { font-size: 25px; line-height: 1; }
    .level-node .node-number { margin-top: -6px; font-size: 10px; font-weight: 800; }
    .level-label { width: 100%; overflow: hidden; margin-top: 8px; color: #d6e0f0; font-size: 11px; font-weight: 650; text-align: center; text-overflow: ellipsis; white-space: nowrap; }
    .level-status { margin-top: 2px; color: var(--muted); font-size: 9px; }
    .level-legend { display: flex; flex-wrap: wrap; justify-content: center; gap: 14px; margin-top: 13px; color: var(--muted); font-size: 10px; }
    .level-legend span { display: inline-flex; align-items: center; gap: 5px; }
    .level-legend i { width: 9px; height: 9px; border-radius: 50%; background: #34445f; }
    .level-legend .legend-current { background: #74d6ef; }
    .level-legend .legend-done { background: #68c99b; }
    .quiz-box { max-width: 900px; margin: 18px auto; }
    .quiz-meta { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; color: var(--muted); font-size: 11px; }
    .briefing { padding: 12px; border-left: 3px solid var(--purple); border-radius: 0 8px 8px 0; background: #191b35; }
    .briefing p { margin: 5px 0; font-size: 13px; }
    .question { margin: 19px 0 13px; font-size: 18px; font-weight: 650; }
    .life-meter { display: flex; align-items: center; gap: 9px; margin: 14px 0; color: #ff8291; font-size: 14px; font-weight: 700; }
    .life-meter .life-icons { letter-spacing: 3px; }
    .life-recovery { margin: 12px 0; padding: 14px; border: 1px solid #8a5360; border-radius: 10px; background: #351c2a; }
    .life-recovery p { margin: 0 0 10px; color: #ffd5dc; }
    .life-shop { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin: 14px 0; }
    .shop-item { padding: 16px; border: 1px solid var(--line); border-radius: 12px; background: #10192b; }
    .shop-item h3 { margin: 0 0 8px; }
    .shop-item p { margin: 0 0 12px; color: var(--muted); }
    .shop-item button { width: 100%; }
    @media (max-width: 560px) { .life-shop { grid-template-columns: 1fr; } }
    .answers { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
    .answer { min-height: 48px; text-align: left; }
    .answer.correct { border-color: #56b889; background: #164a36; }
    .answer.wrong { border-color: #be6477; background: #4a2330; }
    .feedback { min-height: 28px; margin: 14px 0; color: var(--muted); font-size: 13px; }
    .map-layout { display: grid; grid-template-columns: minmax(0, 1fr) 280px; gap: 12px; }
    canvas { display: block; width: 100%; border: 1px solid var(--line); border-radius: 12px; background: #050a15; }
    #star-map { height: min(62vh, 570px); min-height: 360px; cursor: grab; touch-action: none; }
    #star-map.dragging { cursor: grabbing; }
    .map-info { min-height: 360px; }
    .map-fact { min-height: 90px; color: #b4c1d6; font-size: 13px; line-height: 1.6; }
    .map-toolbar { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin: 10px 0; }
    .orbit-layout { display: grid; grid-template-columns: minmax(0, 1fr) 270px; gap: 12px; }
    #orbit-view { height: min(66vh, 620px); min-height: 380px; }
    .planet-list { display: grid; gap: 5px; margin-top: 12px; }
    .planet-row { width: 100%; display: flex; justify-content: space-between; text-align: left; font-size: 11px; }
    .planet-dot { display: inline-block; width: 10px; height: 10px; margin-right: 7px; border-radius: 50%; vertical-align: middle; }
    .article-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .article { padding: 16px; }
    .article p { margin: 0; font-size: 13px; }
    .collection-grid, .achievement-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .collectible, .achievement { min-height: 105px; padding: 13px; }
    .collectible.locked, .achievement.locked { opacity: .54; }
    .collectible strong, .achievement strong { display: block; margin: 7px 0 3px; font-size: 12px; }
    .collectible span, .achievement span { color: var(--muted); font-size: 10px; }
    .rank-list { display: grid; gap: 8px; max-width: 800px; }
    .rank-row { display: flex; justify-content: space-between; gap: 12px; padding: 14px; border: 1px solid var(--line); border-radius: 10px; background: #111a2b; }
    .rank-row.current { border-color: #b995ff; background: #241d3c; }
    .toast { position: fixed; z-index: 5; right: 18px; bottom: 18px; max-width: min(440px, calc(100vw - 36px)); padding: 12px 16px; border: 1px solid #4ea8cc; border-radius: 10px; background: #11233a; box-shadow: 0 10px 30px #0008; }
    .toast[hidden] { display: none; }
    .empty { padding: 25px; border: 1px dashed #354968; border-radius: 12px; color: var(--muted); text-align: center; }
    footer { display: flex; justify-content: space-between; gap: 12px; margin: 22px 2px 8px; color: #8292ad; font-size: 11px; }
    @media (max-width: 930px) {
      .topbar { align-items: flex-start; flex-direction: column; }
      .profile { justify-content: flex-start; }
      .collection-grid, .achievement-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 700px) {
      .app { padding: 14px; }
      h1 { font-size: 24px; }
      h2 { font-size: 16px; }
      h3 { font-size: 13px; }
      p { font-size: 12px; }
      .hero-copy { max-width: 100%; }
      .hero:after, .hero:before { opacity: .22; }
      .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .two-col, .map-layout, .orbit-layout { grid-template-columns: 1fr; }
      .article-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .collection-grid, .achievement-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .answers { grid-template-columns: 1fr; }
      #star-map, #orbit-view { height: 420px; }
      footer { flex-direction: column; }
    }
    @media (max-width: 420px) {
      .level-path { height: 560px; }
      .path-node { width: 120px; }
      .level-node { width: 72px; height: 72px; }
      .topnav button { padding: 7px 8px; font-size: 10px; }
      .hero { padding: 18px; }
    }
  </style>
</head>
<body>
  <main class="app">
    <header class="topbar">
      <a class="brand" href="/solar">COSMIC QUEST<span>SPACE EXPLORER</span></a>
      <nav class="topnav" aria-label="Navigasi game">
        <button data-view="home">Beranda</button>
        <button data-view="missions">Misi</button>
        <button data-view="map">Peta</button>
        <button data-view="orbit">Orbit</button>
        <button data-view="learn">Belajar</button>
        <button data-view="collection">Koleksi</button>
        <button data-view="shop">Toko</button>
        <button data-view="achievements">Pencapaian</button>
        <button data-view="ranking">Ranking</button>
        <a class="course-link" href="/galaxy-strike">Galaxy Strike</a>
        <a class="course-link" href="/lessons">Pelajaran</a>
        <button type="button" id="theme-toggle" aria-label="Ganti tema">☀️ Light</button>
      </nav>
      <div class="profile" id="profile"></div>
    </header>
    <section id="screen"></section>
    <footer><span>Game edukasi astronomi · progress disimpan di browser ini</span><span>By AlifFirstzy · <a href="/solar">Visualizer orbit</a> · <a href="/learn">Panduan astronomi</a> · <a href="/lessons">Pelajaran lengkap</a></span></footer>
  </main>
  <div id="toast" class="toast" role="status" aria-live="polite" hidden></div>
  <script>
    const THEME_KEY = "cosmicQuestTheme";
    function applyTheme(theme) {
      document.documentElement.dataset.theme = theme;
      const toggle = document.getElementById("theme-toggle");
      if (toggle) {
        toggle.textContent = theme === "light" ? "🌙 Dark" : "☀️ Light";
        toggle.setAttribute("aria-label", theme === "light" ? "Ganti ke mode gelap" : "Ganti ke mode terang");
      }
    }
    const savedTheme = localStorage.getItem(THEME_KEY);
    applyTheme(savedTheme === "light" ? "light" : "dark");
    document.getElementById("theme-toggle").addEventListener("click", () => {
      const nextTheme = document.documentElement.dataset.theme === "light" ? "dark" : "light";
      localStorage.setItem(THEME_KEY, nextTheme);
      applyTheme(nextTheme);
    });
    const make = (name, question, choices, answer, fact, mode = "Astronomy Quiz", objectId = null) =>
      ({ name, question, choices, answer, fact, mode, objectId });
    const WORLDS = [
      { name: "Earth", subtitle: "Rumah kita dan langit di sekitarnya", color: "#55c8e8", missions: [
        make("Bumi Berputar", "Apa penyebab utama pergantian siang dan malam?", ["Rotasi Bumi", "Revolusi Bulan", "Matahari mengelilingi Bumi", "Perubahan jarak Bumi"], 0, "Rotasi Bumi pada porosnya menghasilkan siklus siang dan malam."),
        make("Satu Tahun Mengorbit", "Berapa lama Bumi menyelesaikan satu revolusi mengelilingi Matahari?", ["24 jam", "30 hari", "Sekitar 365,25 hari", "10 tahun"], 2, "Satu tahun Bumi berlangsung sekitar 365,24 hari.", "Orbit Simulator", "earth"),
        make("Fase Sang Bulan", "Apa penyebab fase-fase Bulan?", ["Bayangan Bumi setiap minggu", "Bagian Bulan tersinari yang terlihat dari sudut berbeda", "Bulan berubah bentuk", "Awan menutupi Bulan"], 1, "Fase Bulan terjadi karena geometri Matahari-Bumi-Bulan berubah.", "Planet Explorer", "moon"),
        make("Bayangan Gerhana", "Benda apa yang berada di antara Bumi dan Matahari saat gerhana Matahari?", ["Mars", "Bulan", "Venus", "Jupiter"], 1, "Gerhana Matahari terjadi saat Bulan melintas di antara Bumi dan Matahari.", "Cosmic Discovery", "moon"),
        make("Gerhana Bulan", "Apa yang berada di antara Matahari dan Bulan saat gerhana Bulan?", ["Bumi", "Venus", "Bulan", "Saturnus"], 0, "Saat gerhana Bulan, Bulan memasuki bayangan Bumi."),
        make("Koordinat RA", "Right Ascension biasanya diukur dalam satuan apa?", ["Jam, menit, detik", "Kilometer", "Derajat suhu", "Tahun cahaya"], 0, "RA sering diukur dalam jam; 24 jam setara dengan 360 derajat."),
        make("Lintang Langit", "Deklinasi diukur dari garis apa pada bola langit?", ["Ekliptika", "Ekuator langit", "Horizon lokal", "Orbit Bulan"], 1, "Deklinasi menyerupai lintang di bola langit, dari -90 hingga +90 derajat."),
        make("Jalur Ekliptika", "Ekliptika paling tepat didefinisikan sebagai apa?", ["Jalur tampak tahunan Matahari di langit", "Orbit Bulan", "Garis khatulistiwa Bumi", "Jalur Bima Sakti"], 0, "Ekliptika adalah proyeksi bidang orbit Bumi ke bola langit."),
        make("Tarik-Menarik", "Jika jarak dua massa diperbesar, gaya gravitasi akan...", ["Bertambah", "Berkurang", "Selalu nol", "Menjadi magnet"], 1, "Gravitasi berkurang sebanding dengan kuadrat jarak.", "Astronomy Quiz"),
        make("Perisai Atmosfer", "Lapisan ozon membantu menyerap sebagian besar...", ["Gelombang radio", "Sinar ultraviolet berbahaya", "Cahaya tampak", "Gelombang gravitasi"], 1, "Ozon stratosfer menyerap sebagian besar radiasi ultraviolet Matahari.")
      ]},
      { name: "Solar System", subtitle: "Matahari dan keluarga planetnya", color: "#f2bd5b", missions: [
        make("Jantung Tata Surya", "Matahari termasuk jenis bintang apa?", ["Katai merah", "Katai kuning deret utama", "Raksasa biru", "Bintang neutron"], 1, "Matahari adalah bintang deret utama tipe G.", "Star Hunter", "sun"),
        make("Pembalap Merkurius", "Planet mana yang memiliki tahun terpendek?", ["Venus", "Bumi", "Merkurius", "Mars"], 2, "Merkurius mengorbit Matahari dalam sekitar 88 hari Bumi.", "Planet Explorer", "mercury"),
        make("Dunia Terpanas", "Planet terpanas di Tata Surya adalah...", ["Merkurius", "Venus", "Mars", "Jupiter"], 1, "Efek rumah kaca ekstrem di Venus membuat permukaannya sangat panas.", "Planet Explorer", "venus"),
        make("Titik Biru Pucat", "Di planet mana air cair stabil melimpah di permukaan?", ["Bumi", "Mars", "Venus", "Merkurius"], 0, "Bumi diketahui memiliki air cair melimpah di permukaan.", "Planet Explorer", "earth"),
        make("Planet Merah", "Warna kemerahan Mars terutama berasal dari...", ["Es nitrogen", "Oksida besi", "Danau metana", "Awan sulfur"], 1, "Debu Mars mengandung oksida besi yang memberi warna merah-oranye.", "Planet Explorer", "mars"),
        make("Sabuk Asteroid", "Sabuk asteroid utama berada di antara orbit planet apa?", ["Bumi dan Mars", "Mars dan Jupiter", "Jupiter dan Saturnus", "Uranus dan Neptunus"], 1, "Sabuk asteroid utama berada di antara Mars dan Jupiter.", "Cosmic Discovery", "asteroids"),
        make("Raja Planet", "Planet terbesar di Tata Surya adalah...", ["Saturnus", "Neptunus", "Jupiter", "Bumi"], 2, "Jupiter adalah planet terbesar di Tata Surya.", "Planet Explorer", "jupiter"),
        make("Lautan Europa", "Bulan Jupiter mana yang diduga memiliki samudra bawah permukaan?", ["Io", "Europa", "Callisto", "Phobos"], 1, "Bukti permukaan dan medan magnet mendukung adanya samudra bawah permukaan Europa.", "Planet Explorer", "europa"),
        make("Cincin Saturnus", "Cincin Saturnus sebagian besar tersusun dari...", ["Gas hidrogen", "Partikel es dan batuan", "Lava cair", "Debu antarbintang"], 1, "Cincin Saturnus terutama tersusun dari partikel es air dan batuan.", "Planet Explorer", "saturn"),
        make("Danau Titan", "Danau di permukaan Titan terutama berisi...", ["Air cair hangat", "Metana dan etana cair", "Besi cair", "Karbon dioksida cair"], 1, "Titan memiliki danau hidrokarbon, terutama metana dan etana cair.", "Planet Explorer", "titan"),
        make("Kutub Uranus", "Apa yang istimewa dari sumbu rotasi Uranus?", ["Hampir tegak lurus orbit", "Miring sekitar 98 derajat", "Tidak berotasi", "Selalu menunjuk Matahari"], 1, "Uranus tampak berputar menyamping karena sumbu rotasinya sangat miring.", "Planet Explorer", "uranus"),
        make("Angin Neptunus", "Gas apa yang menyerap cahaya merah di atmosfer Neptunus?", ["Metana", "Oksigen", "Helium", "Ozon"], 0, "Metana menyerap cahaya merah dan membantu memberi rona biru Neptunus.", "Planet Explorer", "neptune"),
        make("Status Pluto", "Mengapa Pluto diklasifikasikan sebagai planet katai?", ["Tidak mengorbit Matahari", "Belum membersihkan lingkungan orbitnya", "Tidak hampir bulat", "Tidak punya bulan"], 1, "Pluto mengorbit Matahari dan hampir bulat, tetapi belum membersihkan lingkungan orbitnya.", "Planet Explorer", "pluto"),
        make("Ekor Komet", "Ekor komet umumnya terdorong menjauhi Matahari oleh...", ["Angin Matahari dan tekanan radiasi", "Tarikan Bulan", "Rotasi komet", "Medan magnet Bumi"], 0, "Gas dan debu komet terdorong menjauhi Matahari oleh angin surya dan tekanan radiasi.", "Cosmic Discovery", "comet"),
        make("Angin Matahari", "Angin Matahari terutama terdiri dari...", ["Partikel bermuatan", "Butir pasir", "Gelombang suara", "Bongkahan besi"], 0, "Angin Matahari adalah aliran plasma, terutama proton dan elektron.", "Star Hunter", "sun"),
        make("Orbit oleh Gravitasi", "Apa yang terutama mempertahankan planet pada orbitnya?", ["Tekanan cahaya", "Gravitasi Matahari", "Angin antarbintang", "Magnetisme planet"], 1, "Gravitasi Matahari membelokkan gerak planet sehingga planet tetap mengorbit.", "Orbit Simulator"),
        make("Hukum Kepler Pertama", "Menurut hukum pertama Kepler, orbit planet berbentuk...", ["Lingkaran dengan Matahari di pusat", "Elips dengan Matahari pada salah satu fokus", "Garis lurus", "Spiral menuju Matahari"], 1, "Hukum pertama Kepler menyatakan orbit planet berbentuk elips.", "Orbit Simulator"),
        make("Luas yang Sama", "Planet bergerak paling cepat saat...", ["Paling jauh dari Matahari", "Paling dekat dengan Matahari", "Selalu sama cepat", "Tidak berotasi"], 1, "Planet menyapu luas yang sama dalam waktu sama, jadi lebih cepat dekat perihelion.", "Orbit Simulator"),
        make("Periode dan Jarak", "Dengan T dalam tahun dan a dalam AU, hubungan Kepler untuk planet adalah...", ["T = a", "T² = a³", "T³ = a²", "T² = 1/a"], 1, "Hukum ketiga Kepler memberi T² ≈ a³ untuk planet mengitari Matahari.", "Orbit Simulator"),
        make("Satuan Astronomi", "Satu AU kira-kira sama dengan...", ["Jarak rata-rata Bumi-Matahari", "Jarak Bumi-Bulan", "Diameter Matahari", "Jarak ke bintang terdekat"], 0, "Satu AU sekitar 149,6 juta kilometer.", "Cosmic Discovery", "earth")
      ]},
      { name: "Planet Exploration", subtitle: "Jelajahi planet dan bulan-bulannya", color: "#819dff", missions: [
        make("Atmosfer Merkurius", "Merkurius memiliki...", ["Atmosfer tebal", "Eksosfer sangat tipis", "Lautan metana", "Lapisan ozon tebal"], 1, "Merkurius hanya memiliki eksosfer yang sangat renggang.", "Planet Explorer", "mercury"),
        make("Venus Terbalik", "Venus berotasi dengan arah...", ["Retrograde", "Sangat cepat searah orbit", "Sekali per tahun Bumi", "Tidak sama sekali"], 0, "Venus memiliki rotasi retrograde yang sangat lambat.", "Planet Explorer", "venus"),
        make("Bulan Bumi", "Bulan adalah...", ["Satelit alami Bumi", "Planet katai", "Bintang kecil", "Asteroid buatan"], 0, "Bulan adalah satelit alami Bumi dan terkunci pasang surut.", "Planet Explorer", "moon"),
        make("Gunung Api Raksasa", "Olympus Mons berada di...", ["Venus", "Mars", "Bulan", "Io"], 1, "Olympus Mons adalah gunung berapi perisai raksasa di Mars.", "Planet Explorer", "mars"),
        make("Dua Bulan Mars", "Dua satelit kecil Mars bernama...", ["Europa dan Io", "Phobos dan Deimos", "Titan dan Rhea", "Triton dan Nereid"], 1, "Mars memiliki dua satelit kecil bernama Phobos dan Deimos.", "Planet Explorer", "mars"),
        make("Bintik Merah Jupiter", "Bintik Merah Besar Jupiter adalah...", ["Kawah tumbukan", "Badai raksasa", "Gunung aktif", "Lautan amonia"], 1, "Bintik Merah Besar adalah badai antisiklon raksasa di Jupiter.", "Planet Explorer", "jupiter"),
        make("Gunung Api Io", "Aktivitas vulkanik Io terutama dipicu oleh...", ["Pemanasan pasang surut", "Sinar kosmik", "Atmosfer oksigen", "Benturan Saturnus"], 0, "Tarikan pasang surut Jupiter memanaskan bagian dalam Io.", "Planet Explorer", "io"),
        make("Es Europa", "Mengapa Europa menarik dalam pencarian lingkungan yang mungkin layak huni?", ["Diduga memiliki samudra asin di bawah es", "Lebih panas dari Matahari", "Tidak memiliki air", "Mengorbit Saturnus"], 0, "Europa diduga memiliki samudra cair bawah permukaan; kelayakhuniannya belum dipastikan.", "Planet Explorer", "europa"),
        make("Ganymede Terbesar", "Satelit alami terbesar di Tata Surya adalah...", ["Titan", "Ganymede", "Bulan", "Triton"], 1, "Ganymede, bulan Jupiter, lebih besar diameternya daripada Merkurius.", "Planet Explorer", "ganymede"),
        make("Permukaan Callisto", "Ciri permukaan Callisto yang terkenal adalah...", ["Sangat banyak kawah tua", "Lautan lava aktif", "Cincin es", "Gunung setinggi Olympus Mons"], 0, "Callisto memiliki permukaan tua dan sangat berkawah.", "Planet Explorer", "callisto"),
        make("Langit Titan", "Atmosfer Titan sebagian besar tersusun dari...", ["Nitrogen", "Oksigen", "Hidrogen murni", "Karbon monoksida"], 0, "Atmosfer Titan didominasi nitrogen dengan metana dan hidrokarbon lain.", "Planet Explorer", "titan"),
        make("Semburan Enceladus", "Semburan Enceladus membawa terutama...", ["Uap air dan butiran es", "Lava besi", "Pasir silikat kering", "Oksigen murni"], 0, "Semburan Enceladus memberi petunjuk tentang reservoir air bawah permukaan.", "Planet Explorer", "enceladus"),
        make("Kemiringan Uranus", "Akibat kemiringan sumbu Uranus yang besar adalah...", ["Musim panjang dan ekstrem", "Tidak ada siang atau malam", "Orbit berhenti", "Cincinnya menghilang"], 0, "Kemiringan Uranus membuat wilayah kutub mengalami periode panjang siang atau malam.", "Planet Explorer", "uranus"),
        make("Bulan Triton", "Triton unik karena mengorbit Neptunus secara...", ["Retrograde", "Tepat di cincin", "Searah dengan semua satelit", "Lurus menjauhi Neptunus"], 0, "Orbit retrograde Triton mendukung gagasan bahwa ia ditangkap dari Sabuk Kuiper.", "Planet Explorer", "triton"),
        make("Dunia Katai Ceres", "Ceres berada di...", ["Sabuk asteroid antara Mars dan Jupiter", "Sabuk Kuiper", "Awan Oort", "Orbit Venus"], 0, "Ceres adalah planet katai di sabuk asteroid utama.", "Planet Explorer", "ceres"),
        make("Rover di Mars", "Curiosity adalah...", ["Rover NASA di Mars", "Satelit Jupiter", "Teleskop di Bulan", "Komet"], 0, "Curiosity mendarat di Kawah Gale, Mars, pada 2012.", "Planet Explorer", "mars"),
        make("Langit Tanpa Udara", "Mengapa Bulan sulit mempertahankan atmosfer tebal?", ["Gravitasinya lemah", "Terlalu dekat Bumi", "Tidak menerima cahaya", "Berputar terlalu cepat"], 0, "Gravitasi Bulan yang rendah sulit menahan atmosfer tebal dalam jangka panjang.", "Planet Explorer", "moon"),
        make("Tekanan Venus", "Tekanan permukaan Venus dibandingkan Bumi adalah...", ["Jauh lebih besar, sekitar 90 kali", "Hampir nol", "Sama persis", "Setengah atmosfer"], 0, "Tekanan permukaan Venus sekitar 92 kali tekanan rata-rata Bumi.", "Planet Explorer", "venus"),
        make("Planet di Bintang Lain", "Exoplanet adalah planet yang...", ["Mengorbit bintang selain Matahari", "Mengorbit Bulan", "Tidak punya gravitasi", "Selalu lebih besar Jupiter"], 0, "Exoplanet adalah planet di luar Tata Surya yang mengorbit bintang lain.", "Planet Explorer", "exoplanet"),
        make("Metode Transit", "Metode transit mendeteksi planet ketika...", ["Planet melintas di depan bintang dan cahayanya meredup", "Bintang menjadi planet", "Planet memancarkan radio", "Bulan menutupi Bumi"], 0, "Transit menghasilkan penurunan kecil dan berulang pada kecerlangan bintang.", "Planet Explorer", "exoplanet")
      ]},
      { name: "Stars and Nebulae", subtitle: "Tempat bintang lahir dan berevolusi", color: "#ce84ff", missions: [
        make("Mesin Fusi Bintang", "Di inti Matahari, fusi terutama mengubah...", ["Hidrogen menjadi helium", "Oksigen menjadi air", "Besi menjadi hidrogen", "Karbon menjadi debu"], 0, "Sebagian besar energi Matahari dihasilkan oleh fusi hidrogen menjadi helium.", "Star Hunter", "sun"),
        make("Warna Bintang", "Bintang biru biasanya...", ["Lebih panas dari bintang merah", "Lebih dingin dari bintang merah", "Tidak bercahaya", "Selalu lebih kecil"], 0, "Warna biru umumnya menandakan temperatur lebih tinggi daripada warna merah.", "Star Hunter"),
        make("Masa Raksasa Merah", "Bintang seperti Matahari mengembang menjadi apa setelah hidrogen inti menipis?", ["Raksasa merah", "Bintang neutron langsung", "Lubang hitam supermasif", "Katai cokelat"], 0, "Bintang bermassa rendah-menengah mengembang ke tahap raksasa merah setelah hidrogen inti habis.", "Star Hunter"),
        make("Sisa Katai Putih", "Katai putih adalah...", ["Inti padat sisa bintang", "Bintang yang baru lahir", "Planet es", "Lubang hitam kecil"], 0, "Katai putih adalah sisa inti bintang yang tidak lagi melakukan fusi utama.", "Star Hunter"),
        make("Ledakan Supernova", "Supernova adalah...", ["Ledakan dahsyat pada tahap akhir beberapa bintang", "Gerhana dua bintang", "Badai planet", "Komet menabrak Bulan"], 0, "Supernova dapat terjadi saat inti bintang masif runtuh atau katai putih meledak.", "Star Hunter", "crab"),
        make("Bintang Neutron", "Bintang neutron terutama tersusun dari...", ["Materi sangat rapat yang didominasi neutron", "Gas hidrogen renggang", "Es metana", "Batuan silikat"], 0, "Bintang neutron adalah sisa bintang sangat padat setelah keruntuhan inti.", "Star Hunter"),
        make("Horizon Peristiwa", "Pada horizon peristiwa black hole...", ["Sinyal dari dalam tidak dapat mencapai pengamat jauh", "Gravitasi menjadi nol", "Materi berubah jadi cahaya", "Waktu berhenti untuk semua pengamat"], 0, "Horizon peristiwa adalah batas sebab-akibat, bukan permukaan padat.", "Black Hole Mission", "sagittarius-a"),
        make("Bukan Penyedot Kosmis", "Jika Matahari diganti black hole dengan massa sama, orbit Bumi jauh dari objek akan...", ["Hampir sama, tetapi Bumi kehilangan cahaya dan panas", "Langsung tersedot karena massanya bertambah", "Berubah jadi orbit Bulan", "Berhenti seketika"], 0, "Pada jarak sama, gravitasi luar bergantung pada massa; Bumi menjadi gelap dan dingin.", "Black Hole Mission", "sagittarius-a"),
        make("Cakram Akresi", "Cahaya terang pada cakram akresi berasal dari...", ["Gas panas di luar horizon", "Cahaya yang lolos dari dalam horizon", "Horizon seperti lampu", "Bintang di dalam black hole"], 0, "Materi di luar horizon dapat memanas dan memancarkan radiasi saat mengorbit black hole.", "Black Hole Mission", "sagittarius-a"),
        make("Nebula Orion", "Nebula Orion terutama dikenal sebagai...", ["Wilayah pembentukan bintang", "Galaksi satelit Bumi", "Planet gas", "Sisa Matahari"], 0, "Nebula Orion adalah wilayah pembentukan bintang yang relatif dekat.", "Cosmic Discovery", "orion"),
        make("Awan Antarbintang", "Nebula adalah awan besar yang tersusun terutama dari...", ["Gas dan debu antarbintang", "Batuan planet saja", "Air cair", "Cahaya tanpa materi"], 0, "Nebula dapat menjadi tempat lahir bintang atau sisa evolusi bintang.", "Cosmic Discovery", "orion"),
        make("Paralaks Bintang", "Paralaks tahunan terjadi karena...", ["Perubahan posisi Bumi saat mengorbit Matahari", "Rotasi bintang", "Bintang meledak", "Perubahan warna atmosfer"], 0, "Bintang dekat tampak bergeser terhadap latar jauh saat Bumi berpindah sisi orbit.", "Star Hunter"),
        make("Tahun Cahaya", "Satu tahun cahaya adalah...", ["Jarak yang ditempuh cahaya dalam satu tahun", "Waktu satu orbit planet", "Umur bintang", "Jarak Bumi-Matahari"], 0, "Tahun cahaya adalah satuan jarak, bukan satuan waktu.", "Cosmic Discovery", "sirius"),
        make("Sidik Jari Spektrum", "Garis spektrum membantu astronom mengetahui...", ["Komposisi kimia dan gerak gas", "Massa Bumi", "Orbit Bulan saja", "Jarak Matahari secara langsung"], 0, "Atom dan molekul meninggalkan pola garis spektrum khas dalam cahaya.", "Star Hunter"),
        make("Pasangan Bintang", "Sistem bintang biner terdiri dari...", ["Dua bintang mengorbit pusat massa bersama", "Bintang dan komet", "Dua galaksi bertabrakan", "Bintang tanpa orbit"], 0, "Dalam sistem biner, kedua bintang mengorbit pusat massa bersama.", "Star Hunter"),
        make("Penanda Cepheid", "Cepheid berguna karena...", ["Periode denyut berhubungan dengan luminositas intrinsik", "Semua Cepheid berjarak sama", "Cahayanya tidak berubah", "Hanya ada di Tata Surya"], 0, "Hubungan periode-luminositas Cepheid membantu memperkirakan jarak.", "Star Hunter", "polaris"),
        make("Deret Utama", "Bintang deret utama menyeimbangkan gravitasi dengan...", ["Energi dari fusi hidrogen di inti", "Tekanan angin planet", "Cahaya galaksi", "Panas supernova jauh"], 0, "Sebagian besar masa hidup bintang dihabiskan membakar hidrogen di inti.", "Star Hunter", "sun"),
        make("Bintang Paling Panas", "Bintang biru biasanya memiliki temperatur...", ["Lebih tinggi daripada bintang merah", "Lebih rendah daripada bintang merah", "Sama untuk semua", "Tidak dapat dibandingkan"], 0, "Warna bintang merupakan petunjuk temperatur, meski debu dapat mengubah warna tampak.", "Star Hunter"),
        make("Raksasa yang Meledak", "Bintang sangat masif dapat mengakhiri hidup sebagai...", ["Supernova, lalu bintang neutron atau black hole", "Katai putih tanpa kehilangan massa", "Planet gas", "Nebula yang tetap menjadi bintang"], 0, "Keruntuhan inti bintang masif dapat menghasilkan supernova dan sisa kompak.", "Star Hunter", "crab"),
        make("Nebula Planetari", "Nebula planetari terbentuk ketika...", ["Bintang bermassa rendah-menengah melepas lapisan luar", "Planet membuat cincin", "Galaksi membentuk planet", "Bintang neutron menyerap nebula"], 0, "Nebula planetari adalah lapisan luar bintang tua yang mengembang ke ruang antarbintang.", "Cosmic Discovery", "orion")
      ]},
      { name: "Galaxies", subtitle: "Jelajahi pulau-pulau bintang", color: "#ab84ff", missions: [
        make("Rumah Bima Sakti", "Bima Sakti adalah galaksi...", ["Spiral berbatang", "Elips raksasa", "Tak beraturan tanpa struktur", "Cincin tunggal"], 0, "Bima Sakti diklasifikasikan sebagai galaksi spiral berbatang.", "Galaxy Explorer", "milky-way"),
        make("Lengan Orion", "Tata Surya berada di...", ["Lengan Orion", "Pusat Bima Sakti", "Galaksi Andromeda", "Awan Magellan"], 0, "Matahari berada di Lengan Orion, jauh dari pusat Bima Sakti.", "Galaxy Explorer", "milky-way"),
        make("Tetangga Andromeda", "Galaksi besar terdekat dengan Bima Sakti adalah...", ["Triangulum", "Andromeda", "Sombrero", "Whirlpool"], 1, "Andromeda berjarak sekitar 2,5 juta tahun cahaya.", "Galaxy Explorer", "andromeda"),
        make("Bentuk Galaksi Spiral", "Galaksi spiral umumnya memiliki...", ["Piringan dengan lengan spiral dan tonjolan pusat", "Awan gas tanpa bintang", "Bentuk kubus", "Satu bintang saja"], 0, "Galaksi spiral memiliki piringan, lengan, dan wilayah pusat yang padat.", "Galaxy Explorer"),
        make("Galaksi Elips", "Galaksi elips biasanya tampak...", ["Bulat hingga memanjang", "Seperti piringan berlengan jelas", "Seperti nebula kecil", "Selalu biru"], 0, "Galaksi elips bervariasi dari hampir bulat hingga lonjong.", "Galaxy Explorer"),
        make("Galaksi Tak Beraturan", "Galaksi tak beraturan adalah galaksi yang...", ["Tidak memiliki bentuk teratur yang jelas", "Tidak punya bintang", "Lebih kecil dari planet", "Selalu di pusat gugus"], 0, "Interaksi gravitasi dapat membantu membentuk struktur galaksi tak beraturan.", "Galaxy Explorer"),
        make("Gugus Galaksi", "Gugus galaksi diikat terutama oleh...", ["Gravitasi", "Angin Matahari", "Tekanan cahaya", "Medan magnet Bumi"], 0, "Gugus galaksi terikat gravitasi dan mengandung gas panas serta materi gelap.", "Galaxy Explorer"),
        make("Materi Gelap", "Keberadaan materi gelap terutama disimpulkan dari...", ["Pengaruh gravitasi pada gerak dan cahaya", "Cahayanya yang terang", "Bau gas galaksi", "Suhu planet"], 0, "Materi gelap disimpulkan dari efek gravitasinya; identitas partikelnya belum diketahui.", "Galaxy Explorer"),
        make("Kurva Rotasi", "Mengapa kurva rotasi galaksi menjadi petunjuk materi gelap?", ["Bintang luar bergerak lebih cepat dari perkiraan massa tampak", "Galaksi tidak berotasi", "Bintang luar tanpa gravitasi", "Semua galaksi sama"], 0, "Kurva rotasi banyak galaksi sulit dijelaskan hanya dengan materi bercahaya.", "Galaxy Explorer"),
        make("Sagittarius A*", "Sagittarius A* adalah...", ["Black hole supermasif di pusat Bima Sakti", "Bintang terdekat", "Nebula planetari", "Planet katai"], 0, "Sagittarius A* terkait black hole bermassa sekitar empat juta Matahari.", "Black Hole Mission", "sagittarius-a"),
        make("Lensa Gravitasi", "Lensa gravitasi terjadi ketika...", ["Gravitasi massa membelokkan cahaya latar", "Cahaya berhenti", "Bintang memantulkan suara", "Atmosfer membuat gerhana"], 0, "Relativitas umum memprediksi massa membelokkan lintasan cahaya.", "Galaxy Explorer"),
        make("Pergeseran Merah", "Pergeseran merah kosmologis berarti cahaya bergeser ke...", ["Panjang gelombang lebih panjang", "Lebih pendek", "Gelombang suara", "Tanpa spektrum"], 0, "Ekspansi ruang meregangkan panjang gelombang cahaya galaksi jauh.", "Galaxy Explorer"),
        make("Tabrakan Galaksi", "Saat dua galaksi bertemu, bintang-bintangnya biasanya...", ["Jarang bertabrakan langsung", "Semuanya langsung bertabrakan", "Berubah menjadi planet", "Berhenti bergerak"], 0, "Jarak antarbintang sangat besar; gravitasi lebih sering mengubah bentuk galaksi.", "Galaxy Explorer"),
        make("Gugus Bola", "Gugus globular adalah...", ["Kumpulan rapat bintang yang terikat gravitasi", "Planet bercincin", "Nebula tanpa bintang", "Galaksi satu bintang"], 0, "Gugus globular berisi banyak bintang tua yang terikat gravitasi.", "Star Hunter"),
        make("Quasar Bercahaya", "Energi quasar terutama berasal dari...", ["Materi yang memanas saat mengitari black hole supermasif", "Fusi planet", "Pantulan Bulan", "Asteroid kecil"], 0, "Quasar adalah inti galaksi aktif sangat terang yang ditenagai akresi.", "Galaxy Explorer"),
        make("Grup Lokal", "Bima Sakti dan Andromeda termasuk...", ["Grup Lokal", "Gugus Virgo", "Gugus Coma", "Awan Oort"], 0, "Grup Lokal mencakup Bima Sakti, Andromeda, Triangulum, dan galaksi katai.", "Galaxy Explorer", "andromeda"),
        make("Melihat Masa Lalu", "Mengapa galaksi sangat jauh tampak seperti masa lalu?", ["Cahayanya membutuhkan waktu lama untuk tiba", "Galaksi bergerak mundur", "Teleskop mengubah usianya", "Waktu berhenti"], 0, "Objek jauh terlihat seperti saat cahayanya dipancarkan.", "Galaxy Explorer"),
        make("Jaringan Kosmik", "Galaksi pada skala terbesar tersusun dalam...", ["Filamen dan lembaran jaringan kosmik", "Satu garis lurus", "Orbit planet", "Lapisan atmosfer"], 0, "Materi membentuk filamen, simpul, dan rongga besar yang disebut jaringan kosmik.", "Galaxy Explorer"),
        make("Galaksi Kerdil", "Awan Magellan adalah...", ["Galaksi satelit Bima Sakti", "Bulan Saturnus", "Nebula Tata Surya", "Katai putih"], 0, "Awan Magellan Besar dan Kecil adalah galaksi satelit Bima Sakti.", "Galaxy Explorer", "milky-way"),
        make("Pusat Galaksi Aktif", "Sumber energi utama banyak inti galaksi aktif adalah...", ["Akresi ke black hole supermasif", "Pembakaran batuan", "Cahaya pantulan planet", "Gravitasi Bulan"], 0, "Akresi gas ke black hole supermasif dapat menghasilkan energi sangat kuat.", "Galaxy Explorer")
      ]},
      { name: "Universe", subtitle: "Dari Big Bang ke alam semesta teramati", color: "#5ad7bb", missions: [
        make("Jejak Big Bang", "Model Big Bang menjelaskan bahwa alam semesta...", ["Berkembang dari keadaan awal panas dan rapat", "Meledak dari satu titik di ruang kosong", "Selalu statis", "Terbentuk dari tabrakan planet"], 0, "Big Bang menggambarkan ekspansi ruang dari keadaan awal panas dan rapat.", "Cosmic Discovery", "cmb"),
        make("Cahaya Purba", "CMB adalah...", ["Radiasi sisa alam semesta awal", "Cahaya Bulan", "Sinyal radio satu bintang", "Bayangan galaksi"], 0, "CMB adalah cahaya sisa kosmos awal yang kini teramati sebagai gelombang mikro.", "Cosmic Discovery", "cmb"),
        make("Umur Kosmos", "Perkiraan umur alam semesta saat ini sekitar...", ["13,8 miliar tahun", "4,5 juta tahun", "100 miliar tahun", "365 hari"], 0, "Pengukuran kosmologi menunjukkan umur alam semesta sekitar 13,8 miliar tahun.", "Cosmic Discovery", "cmb"),
        make("Horizon Teramati", "Mengapa radius alam semesta teramati lebih besar dari 13,8 miliar tahun cahaya?", ["Ruang mengembang selama cahaya merambat", "Cahaya lebih cepat dari c", "Umur kosmos salah", "Bintang memendekkan jarak"], 0, "Ekspansi ruang membuat jarak kini ke wilayah jauh lebih besar dari waktu tempuh cahayanya.", "Cosmic Discovery", "cmb"),
        make("Ekspansi Mempercepat", "Percepatan ekspansi alam semesta dikaitkan dengan...", ["Energi gelap", "Angin Matahari", "Ozon", "Fusi Bumi"], 0, "Energi gelap adalah nama untuk penyebab yang belum dipahami dari percepatan ekspansi.", "Cosmic Discovery", "cmb"),
        make("Materi Tak Bercahaya", "Materi gelap terutama disimpulkan melalui...", ["Pengaruh gravitasi pada materi dan cahaya", "Warna biru", "Suhu permukaan", "Gelombang suara"], 0, "Materi gelap berbeda dari energi gelap dan disimpulkan melalui gravitasi.", "Galaxy Explorer", "milky-way"),
        make("Masa Depan Bintang", "Banyak unsur berat terbentuk atau tersebar melalui...", ["Evolusi dan ledakan bintang tertentu", "Penguapan laut", "Fase Bulan", "Gesekan satelit"], 0, "Evolusi bintang, supernova, dan penggabungan objek kompak menyebarkan unsur berat.", "Star Hunter", "crab"),
        make("Dunia di Luar Sana", "Exoplanet dapat ditemukan lewat...", ["Transit, kecepatan radial, pencitraan langsung", "Hanya suara", "Cuaca Bumi", "Kawah Bulan"], 0, "Astronom memakai beberapa teknik karena sinyal planet kecil dibanding cahaya bintangnya.", "Planet Explorer", "exoplanet"),
        make("Zona Layak Huni", "Zona layak huni adalah wilayah tempat...", ["Air cair mungkin ada jika kondisi atmosfer sesuai", "Pasti ada kehidupan", "Semua planet punya laut", "Bintang tak memancarkan energi"], 0, "Zona layak huni hanya petunjuk suhu potensial, bukan bukti kehidupan.", "Planet Explorer", "exoplanet"),
        make("Pertanyaan Kosmik", "Bagaimana astronom menguji model alam semesta?", ["Membandingkan prediksi dengan pengamatan", "Memilih jawaban menarik", "Mengabaikan data baru", "Menolak perubahan model"], 0, "Sains menguji prediksi dengan bukti dan memperbarui penjelasan bila diperlukan.", "Cosmic Discovery")
      ]}
    ];
    const WORLD_LEVEL_COUNTS = [5,5,5,5,5,5];
    const uniqueQuestions = items => {
      const seen = new Set();
      return items.filter(item => {
        const key = item.question.trim().toLocaleLowerCase();
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      });
    };
    const QUESTION_BANK = uniqueQuestions(WORLDS.flatMap(world => world.missions));
    function questionsForLevel(id, worldIndex, levelIndex) {
      const levelQuestion = WORLDS[worldIndex].missions[levelIndex];
      const questionPool = QUESTION_BANK.filter(item => item.question !== levelQuestion.question);
      let randomState = (id * 374761393 + worldIndex * 668265263) >>> 0;
      const nextRandom = () => {
        randomState = (Math.imul(randomState, 1664525) + 1013904223) >>> 0;
        return randomState / 4294967296;
      };
      for (let index = questionPool.length - 1; index > 0; index--) {
        const swapIndex = Math.floor(nextRandom() * (index + 1));
        [questionPool[index], questionPool[swapIndex]] = [questionPool[swapIndex], questionPool[index]];
      }
      const selected = [levelQuestion, ...questionPool.slice(0, 14)];
      return selected.map((seed, questionIndex) => {
        const choices = [...seed.choices];
        for (let index = choices.length - 1; index > 0; index--) {
          const swapIndex = (id * 17 + worldIndex * 11 + questionIndex * 7 + index * 3) % (index + 1);
          [choices[index], choices[swapIndex]] = [choices[swapIndex], choices[index]];
        }
        return {
          question: seed.question,
          choices,
          answer: choices.indexOf(seed.choices[seed.answer]),
          fact: seed.fact
        };
      });
    }
    const LEVELS = [];
    for (const [worldIndex, world] of WORLDS.entries()) {
      for (const [levelIndex, seed] of world.missions.slice(0, WORLD_LEVEL_COUNTS[worldIndex]).entries()) {
        const id = LEVELS.length + 1;
        const difficulty = id <= 10 ? "Mudah" : id <= 20 ? "Menengah" : "Menantang";
        LEVELS.push({
          id, world: world.name, worldIndex, name: seed.name, questions: questionsForLevel(id, worldIndex, levelIndex), mode: seed.mode,
          objectId: seed.objectId, difficulty, stars: difficulty === "Menantang" ? 3 : difficulty === "Menengah" ? 2 : 1,
          description: `Jelajahi ${seed.name.toLowerCase()} dan pelajari petunjuk astronomi secara ilmiah.`,
          challenge: `Analisis tantangan ${seed.name.toLowerCase()}, pilih jawaban yang didukung oleh fakta, lalu catat penemuanmu.`
        });
      }
    }
    const OBJECTS = [
      {id:"sun",name:"Matahari",kind:"Bintang",x:180,y:300,color:"#ffd16a",fact:"Bintang deret utama tipe G yang mengandung sekitar 99,86% massa Tata Surya."},
      {id:"mercury",name:"Merkurius",kind:"Planet",x:225,y:270,color:"#b5a691",fact:"Planet terkecil; satu tahun berlangsung sekitar 88 hari Bumi."},
      {id:"venus",name:"Venus",kind:"Planet",x:242,y:335,color:"#e9be75",fact:"Atmosfer karbon dioksida tebal menghasilkan efek rumah kaca ekstrem."},
      {id:"earth",name:"Bumi",kind:"Planet",x:265,y:255,color:"#539ff5",fact:"Satu-satunya dunia yang diketahui memiliki kehidupan."},
      {id:"moon",name:"Bulan",kind:"Satelit",x:286,y:225,color:"#d6dae3",fact:"Satelit alami Bumi yang terkunci pasang surut."},
      {id:"mars",name:"Mars",kind:"Planet",x:285,y:350,color:"#e2674d",fact:"Debu kaya oksida besi memberi Mars warna merah."},
      {id:"asteroids",name:"Sabuk asteroid",kind:"Benda kecil",x:340,y:300,color:"#b7a696",fact:"Sabuk asteroid utama berada antara Mars dan Jupiter."},
      {id:"comet",name:"Komet",kind:"Benda kecil",x:380,y:225,color:"#98daf5",fact:"Gas dan debu komet membentuk koma serta ekor saat mendekati Matahari."},
      {id:"jupiter",name:"Jupiter",kind:"Planet",x:415,y:255,color:"#d3ad85",fact:"Planet terbesar; atmosfernya memiliki badai Bintik Merah Besar."},
      {id:"io",name:"Io",kind:"Satelit",x:450,y:220,color:"#ddc35b",fact:"Bulan vulkanik aktif yang dipanaskan oleh pasang surut Jupiter."},
      {id:"europa",name:"Europa",kind:"Satelit",x:475,y:240,color:"#c5d5e3",fact:"Bulan es Jupiter yang diduga menyimpan samudra asin di bawah permukaan."},
      {id:"ganymede",name:"Ganymede",kind:"Satelit",x:488,y:270,color:"#b7bec1",fact:"Satelit alami terbesar di Tata Surya."},
      {id:"callisto",name:"Callisto",kind:"Satelit",x:475,y:295,color:"#8a8b8f",fact:"Bulan Jupiter dengan permukaan tua dan sangat berkawah."},
      {id:"saturn",name:"Saturnus",kind:"Planet",x:500,y:350,color:"#e0cc94",fact:"Cincinnya tersusun terutama dari partikel es dan batuan."},
      {id:"titan",name:"Titan",kind:"Satelit",x:535,y:375,color:"#cc9b5e",fact:"Satelit Saturnus dengan atmosfer tebal dan danau hidrokarbon."},
      {id:"enceladus",name:"Enceladus",kind:"Satelit",x:530,y:405,color:"#d6e7f4",fact:"Semburan air dan es memberi petunjuk tentang samudra bawah permukaan."},
      {id:"uranus",name:"Uranus",kind:"Planet",x:590,y:255,color:"#74ccd4",fact:"Sumbu rotasinya miring hampir 98 derajat."},
      {id:"neptune",name:"Neptunus",kind:"Planet",x:645,y:345,color:"#5b7eee",fact:"Raksasa es jauh dengan angin atmosfer yang sangat kencang."},
      {id:"triton",name:"Triton",kind:"Satelit",x:675,y:380,color:"#a7c5de",fact:"Satelit Neptunus dengan orbit retrograde."},
      {id:"pluto",name:"Pluto",kind:"Planet katai",x:650,y:440,color:"#beab99",fact:"Planet katai di Sabuk Kuiper yang belum membersihkan lingkungan orbitnya."},
      {id:"ceres",name:"Ceres",kind:"Planet katai",x:360,y:335,color:"#aeb2b5",fact:"Planet katai terbesar di sabuk asteroid utama."},
      {id:"orion",name:"Nebula Orion",kind:"Nebula",x:740,y:170,color:"#be70f1",fact:"Awan gas dan debu tempat bintang-bintang baru terbentuk."},
      {id:"crab",name:"Nebula Kepiting",kind:"Sisa supernova",x:780,y:255,color:"#ef81b2",fact:"Sisa supernova yang diamati manusia pada tahun 1054."},
      {id:"sirius",name:"Sirius",kind:"Bintang",x:805,y:340,color:"#aad6ff",fact:"Bintang paling terang di langit malam Bumi berdasarkan kecerlangan tampaknya."},
      {id:"polaris",name:"Polaris",kind:"Bintang",x:735,y:390,color:"#ffe8b7",fact:"Bintang yang berada dekat arah kutub langit utara."},
      {id:"sagittarius-a",name:"Sagittarius A*",kind:"Black hole",x:850,y:195,color:"#d076ff",fact:"Objek kompak di pusat Bima Sakti bermassa sekitar empat juta Matahari."},
      {id:"milky-way",name:"Bima Sakti",kind:"Galaksi",x:875,y:300,color:"#9794ff",fact:"Galaksi spiral berbatang rumah Tata Surya; Matahari berada di Lengan Orion."},
      {id:"andromeda",name:"Andromeda",kind:"Galaksi",x:900,y:405,color:"#b99dff",fact:"Galaksi besar tetangga Grup Lokal, sekitar 2,5 juta tahun cahaya jauhnya."},
      {id:"exoplanet",name:"Exoplanet",kind:"Planet ekstrasurya",x:940,y:250,color:"#79ced7",fact:"Planet yang mengorbit bintang selain Matahari."},
      {id:"kepler-186f",name:"Kepler-186f",kind:"Exoplanet",x:930,y:470,color:"#b485ff",fact:"Exoplanet seukuran Bumi di zona layak huni bintangnya; kondisi permukaannya belum diketahui."},
      {id:"cmb",name:"CMB",kind:"Radiasi kosmik",x:820,y:500,color:"#6bd5e6",fact:"Cahaya sisa alam semesta awal yang kini teramati sebagai gelombang mikro."}
    ];
    const ARTICLES = [
      ["Koordinat langit", "Right Ascension (RA) dan Declination (Dec) memetakan posisi benda di bola langit. RA biasanya ditulis dalam jam; Dec diukur dari ekuator langit dalam derajat."],
      ["Lintasan ekliptika", "Ekliptika adalah proyeksi bidang orbit Bumi pada bola langit, sekaligus jalur tampak tahunan Matahari. Planet tampak dekat jalur ini karena orbitnya hampir sebidang."],
      ["Gravitasi Newton", "Setiap massa menarik massa lain. Gaya gravitasi berkurang saat jarak bertambah; gravitasi Matahari menjaga planet tetap mengorbit."],
      ["Hukum Kepler", "Hukum I: setiap orbit planet berbentuk elips dengan Matahari di salah satu fokus. Hukum II: garis Matahari–planet menyapu luas yang sama dalam selang waktu yang sama, sehingga planet bergerak lebih cepat saat dekat Matahari. Hukum III: kuadrat periode sebanding dengan pangkat tiga sumbu semi-mayor (T² ∝ a³); untuk Matahari, T dalam tahun dan a dalam AU menghasilkan T² ≈ a³."],
      ["Bintang dan nebula", "Bintang menghasilkan energi terutama lewat fusi di intinya. Nebula adalah awan gas dan debu; sebagian menjadi tempat lahir bintang."],
      ["Supernova", "Beberapa bintang masif berakhir melalui keruntuhan inti dan supernova. Ledakan menyebarkan unsur serta dapat meninggalkan bintang neutron atau black hole."],
      ["Black hole", "Black hole adalah wilayah ruang-waktu dengan horizon peristiwa, batas tempat sinyal dari dalam tidak dapat keluar. Materi panas di luar horizon dapat memancarkan cahaya."],
      ["Galaksi", "Galaksi adalah sistem bintang, gas, debu, dan materi gelap yang terikat gravitasi. Bima Sakti adalah galaksi spiral berbatang."],
      ["Exoplanet", "Exoplanet mengorbit bintang selain Matahari. Metode transit mengukur peredupan bintang ketika planet melintas di depannya."],
      ["Big Bang dan kosmos", "Model Big Bang menggambarkan alam semesta yang mengembang dari keadaan awal panas dan rapat. CMB merupakan radiasi sisa yang dapat diamati hingga kini."],
      ["Alam semesta teramati", "Batas alam semesta teramati ditentukan oleh usia kosmos dan perjalanan cahaya. Ekspansi ruang membuat jarak kini ke objek terjauh lebih besar daripada waktu tempuh cahayanya."]
    ];
    const DAILY = [
      ["Planet mana memiliki cincin paling menonjol?", ["Saturnus", "Bumi", "Merkurius", "Mars"], 0, "Saturnus memiliki sistem cincin paling luas dan mudah diamati."],
      ["Apa nama galaksi tempat Tata Surya berada?", ["Andromeda", "Bima Sakti", "Triangulum", "Sombrero"], 1, "Tata Surya berada di galaksi Bima Sakti."],
      ["Tahun cahaya adalah satuan...", ["Jarak", "Waktu", "Massa", "Suhu"], 0, "Tahun cahaya adalah jarak yang ditempuh cahaya dalam setahun."],
      ["Benda apa yang menjadi pusat Tata Surya?", ["Bumi", "Jupiter", "Matahari", "Bulan"], 2, "Matahari adalah bintang pusat Tata Surya."],
      ["Bintang biru biasanya memiliki temperatur yang...", ["Lebih tinggi", "Lebih rendah", "Sama", "Tidak terukur"], 0, "Bintang biru umumnya lebih panas daripada bintang merah."],
      ["Apa yang dimaksud dengan exoplanet?", ["Planet di luar Tata Surya", "Planet tanpa orbit", "Bulan terbesar", "Bintang mati"], 0, "Exoplanet adalah planet yang mengorbit bintang selain Matahari."],
      ["Apa penyebab utama pasang surut di Bumi?", ["Gravitasi Bulan dan Matahari", "Angin Matahari", "Cahaya bintang", "Rotasi Mars"], 0, "Tarikan gravitasi Bulan dan Matahari menghasilkan gaya pasang surut."]
    ];
    const RANKS = [[1,"Space Rookie"],[5,"Planet Explorer"],[10,"Star Observer"],[15,"Galaxy Navigator"],[20,"Cosmic Scientist"],[25,"Universe Master"]];
    const ACHIEVEMENTS = [
      {id:"first",name:"Lepas Landas",description:"Selesaikan misi pertama.",kind:"missions",target:1},
      {id:"earth",name:"Penjaga Bumi",description:"Selesaikan 5 level pertama.",kind:"missions",target:5},
      {id:"solar",name:"Pemandu Tata Surya",description:"Selesaikan 10 level.",kind:"missions",target:10},
      {id:"planet",name:"Planet Pro",description:"Selesaikan 15 level.",kind:"missions",target:15},
      {id:"star",name:"Pemburu Bintang",description:"Temukan 5 benda langit.",kind:"discoveries",target:5},
      {id:"galaxy",name:"Pemandu Galaksi",description:"Selesaikan 25 level.",kind:"missions",target:25},
      {id:"universe",name:"Penjelajah Semesta",description:"Selesaikan seluruh 30 level.",kind:"missions",target:30},
      {id:"collector",name:"Kolektor Kosmik",description:"Temukan 15 benda langit.",kind:"discoveries",target:15},
      {id:"streak7",name:"Astronom Konsisten",description:"Jaga streak harian selama 7 hari.",kind:"streak",target:7},
      {id:"streak30",name:"Penjaga Langit",description:"Jaga streak harian selama 30 hari.",kind:"streak",target:30}
    ];
    const SAVE_KEY = "cosmicQuestSpaceExplorerV1";
    let storageKey = SAVE_KEY;
    let activeAccountId = null;
    let progressIdentityReady = false;
    let progressRestoreGeneration = 0;
    const MAX_LEVELS = WORLD_LEVEL_COUNTS.reduce((total, count) => total + count, 0);
    const emptyState = () => ({progressVersion:2,xp:0,coins:0,stars:0,lives:5,livesDate:new Date().toISOString().slice(0,10),completed:[],questionRewards:[],discoveries:[],achievements:[],dailyDate:"",dailyDone:false,dailyStreak:0,lastDailyDate:""});
    let state = emptyState();
    let view = "home", activeLevel = null, quizQuestionIndex = 0, quizCorrect = false, quizFeedback = "";
    let quizWrongAnswers = [], dailyWrongAnswers = [];
    let selectedObject = OBJECTS[0].id, selectedPlanet = "earth", orbitPaused = false, orbitSpeed = 1, simTime = 0;
    let mapZoom = 1, mapPanX = 0, mapPanY = 0, mapDragging = null, orbitZoom = 1, animationFrame = 0;
    let toastTimer = 0, dailyCorrect = false, dailyFeedback = "";
    const screen = document.getElementById("screen");
    const profile = document.getElementById("profile");
    const toast = document.getElementById("toast");
    function normalizeState(saved) {
      if (!saved || typeof saved !== "object" || Array.isArray(saved)) return emptyState();
      return {
        ...emptyState(), ...saved, progressVersion:2,
        xp: Math.max(0, Number(saved.xp) || 0), coins: Math.max(0, Number(saved.coins) || 0),
        stars: Math.max(0, Number(saved.stars) || 0),
        lives: Number.isInteger(saved.lives) ? Math.max(0, Math.min(5, saved.lives)) : 5,
        livesDate: typeof saved.livesDate === "string" && /^\d{4}-\d{2}-\d{2}$/.test(saved.livesDate) ? saved.livesDate : new Date().toISOString().slice(0,10),
        completed: saved.progressVersion === 2 && Array.isArray(saved.completed) ? [...new Set(saved.completed.filter(n => Number.isInteger(n) && n >= 1 && n <= MAX_LEVELS))] : [],
        questionRewards: Array.isArray(saved.questionRewards) ? [...new Set(saved.questionRewards.filter(key => {
          if (typeof key !== "string") return false;
          const parts = key.split(":").map(Number);
          return parts.length === 2 && Number.isInteger(parts[0]) && parts[0] >= 1 && parts[0] <= MAX_LEVELS &&
            Number.isInteger(parts[1]) && parts[1] >= 0 && parts[1] < 15;
        }))] : [],
        discoveries: Array.isArray(saved.discoveries) ? [...new Set(saved.discoveries.filter(id => OBJECTS.some(obj => obj.id === id)))] : [],
        achievements: Array.isArray(saved.achievements) ? [...new Set(saved.achievements.filter(id => ACHIEVEMENTS.some(item => item.id === id)))] : [],
        dailyDate: typeof saved.dailyDate === "string" ? saved.dailyDate : "",
        dailyDone: saved.dailyDone === true,
        dailyStreak: Math.max(0, Math.min(36500, Math.floor(Number(saved.dailyStreak) || 0))),
        lastDailyDate: typeof saved.lastDailyDate === "string" ? saved.lastDailyDate : ""
      };
    }
    function loadState(key = storageKey) {
      try {
        const saved = JSON.parse(localStorage.getItem(key) || "{}");
        return normalizeState(saved);
      } catch (error) {
        setTimeout(() => notify("Data progress browser rusak atau tidak terbaca. Progress baru dimulai."), 0);
        return emptyState();
      }
    }
    function save() {
      if (!progressIdentityReady) return;
      const serialized = JSON.stringify(state);
      try { localStorage.setItem(storageKey, serialized); }
      catch (error) { notify("Progress belum tersimpan di browser: " + error.message); }
      fetch("/api/progress", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({...state, accountId: activeAccountId}),
        keepalive: true
      }).then(async response => {
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
      }).catch(error => notify("Progress belum tersimpan ke file lokal: " + error.message));
    }
    async function restoreServerProgress() {
      const generation = ++progressRestoreGeneration;
      progressIdentityReady = false;
      try {
        const accountResponse = await fetch("/api/account", {cache:"no-store"});
        const accountResult = await accountResponse.json();
        if (!accountResponse.ok) throw new Error(accountResult.error || `HTTP ${accountResponse.status}`);
        const accountId = accountResult.authenticated && accountResult.user ? accountResult.user.id : null;
        if (accountResult.authenticated && (typeof accountId !== "string" || !/^[a-f0-9]{32}$/.test(accountId))) {
          throw new Error("Identitas akun tidak valid.");
        }
        if (generation !== progressRestoreGeneration) return;
        activeAccountId = accountId;
        storageKey = accountId ? `${SAVE_KEY}:account:${accountId}` : SAVE_KEY;
        state = loadState(storageKey);

        const response = await fetch("/api/progress", {cache:"no-store"});
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
        if (generation !== progressRestoreGeneration) return;
        progressIdentityReady = true;
        if (result !== null) {
          const needsMigration = result.progressVersion !== 2 || !Number.isInteger(result.lives) || typeof result.livesDate !== "string";
          state = normalizeState(result);
          localStorage.setItem(storageKey, JSON.stringify(state));
          if (needsMigration) save();
        }
      } catch (error) {
        notify("Progress server tidak dapat dibaca; perubahan belum akan disimpan: " + error.message);
      }
      if (generation !== progressRestoreGeneration) return;
      const today = new Date().toISOString().slice(0,10);
      if (state.dailyDate !== today) { state.dailyDate = today; state.dailyDone = false; save(); }
      else if (state.xp || state.completed.length || state.discoveries.length) save();
      refreshLives();
      render();
    }
    window.addEventListener("cosmic-account-changed", () => {
      progressIdentityReady = false;
      activeAccountId = null;
      state = emptyState();
      render();
      restoreServerProgress();
    });
    function notify(message) {
      toast.textContent = message;
      toast.hidden = false;
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => { toast.hidden = true; }, 4200);
    }
    function playerLevel() { return Math.min(100, Math.floor(state.xp / 300) + 1); }
    function dateKey(offset = 0) {
      const date = new Date();
      date.setUTCDate(date.getUTCDate() + offset);
      return date.toISOString().slice(0,10);
    }
    function refreshLives() {
      const today = dateKey();
      if (state.livesDate === today) return false;
      state.lives = 5;
      state.livesDate = today;
      save();
      return true;
    }
    function lifeMeter() {
      return `<div class="life-meter" aria-label="${state.lives} dari 5 nyawa tersisa"><span>Nyawa</span><span class="life-icons" aria-hidden="true">${"❤️".repeat(state.lives)}${"🖤".repeat(5-state.lives)}</span><span>${state.lives}/5</span></div>`;
    }
    function lifeRecovery() {
      if (state.lives > 0) return "";
      return `<div class="life-recovery"><p>Nyawa habis. Beli 1 nyawa seharga 50 koin atau beli 5 nyawa seharga 250 koin.</p><button data-view="shop">Buka toko nyawa</button></div>`;
    }
    function buyLives(count) {
      refreshLives();
      if (!Number.isInteger(count) || count < 1) { notify("Jumlah nyawa tidak valid."); return; }
      if (count > 5) { notify("Maksimal nyawa adalah 5."); return; }
      if (state.lives >= 5) { notify("Nyawa kamu sudah penuh."); return; }
      const cost = count === 5 ? 250 : count * 50;
      if (state.coins < cost) { notify(`Koin belum cukup. Dibutuhkan ${cost} koin.`); return; }
      const purchased = count === 5 ? 5 - state.lives : Math.min(count, 5 - state.lives);
      state.coins -= cost;
      state.lives = Math.min(5, state.lives + purchased);
      state.livesDate = dateKey();
      save();
      notify(`Berhasil membeli ${purchased} nyawa. Nyawa: ${state.lives}/5.`);
      render();
    }
    function currentStreak() {
      return state.lastDailyDate === dateKey() || state.lastDailyDate === dateKey(-1) ? state.dailyStreak : 0;
    }
    function rankName() {
      let rank = RANKS[0][1];
      for (const [required, title] of RANKS) if (playerLevel() >= required) rank = title;
      return rank;
    }
    function checkAchievements() {
      const unlocked = [];
      for (const item of ACHIEVEMENTS) {
        const current = item.kind === "missions" ? state.completed.length :
          item.kind === "discoveries" ? state.discoveries.length : currentStreak();
        if (current >= item.target && !state.achievements.includes(item.id)) {
          state.achievements.push(item.id); unlocked.push(item.name);
        }
      }
      if (unlocked.length) notify("Pencapaian terbuka: " + unlocked.join(", "));
    }
    function unlocked(level) {
      return level.id === 1 || state.completed.includes(level.id) || state.completed.includes(level.id - 1);
    }
    function nextLevel() { return LEVELS.find(level => !state.completed.includes(level.id)); }
    function updateProfile() {
      profile.innerHTML = `<span><strong>${rankName()}</strong> · Level ${playerLevel()}</span><span>${state.xp} XP</span><span>${state.coins} koin</span><span>${state.stars} bintang</span><span class="life-count" aria-label="${state.lives} dari 5 nyawa">❤️ ${state.lives}/5 nyawa</span><span>Streak ${currentStreak()} hari</span>`;
    }
    function navigate(next) {
      stopLearnSpeech();
      view = next;
      cancelAnimationFrame(animationFrame);
      render();
    }
    function openMission(id) {
      refreshLives();
      const level = LEVELS[id - 1];
      if (!level || !unlocked(level)) { notify("Selesaikan level sebelumnya untuk membuka misi ini."); return; }
      activeLevel = level;
      quizQuestionIndex = 0;
      quizCorrect = false;
      quizWrongAnswers = [];
      quizFeedback = "Pilih jawaban terbaik. Kamu boleh mencoba lagi jika belum tepat.";
      navigate("quiz");
    }
    function discover(id, award = true) {
      const item = OBJECTS.find(object => object.id === id);
      if (!item || state.discoveries.includes(id)) return false;
      state.discoveries.push(id);
      if (award) { state.xp += 15; state.coins += 8; }
      checkAchievements();
      save();
      return true;
    }
    function completeMission() {
      if (!activeLevel || !quizCorrect || quizQuestionIndex !== activeLevel.questions.length - 1) return;
      const level = activeLevel;
      let found = false;
      if (!state.completed.includes(level.id)) {
        state.completed.push(level.id);
        state.completed.sort((a,b) => a-b);
        state.stars += level.stars;
        found = discover(level.objectId, false);
        checkAchievements(); save();
        notify(`Misi selesai! +${level.stars} bintang.${found ? " Penemuan baru masuk koleksi!" : ""}`);
      }
      activeLevel = null;
      navigate("missions");
    }
    function dailyIndex() {
      const dayNumber = Math.floor(Date.now() / 86400000);
      return dayNumber % DAILY.length;
    }
    function beginDaily() {
      refreshLives();
      const today = new Date().toISOString().slice(0,10);
      if (state.dailyDate !== today) { state.dailyDate = today; state.dailyDone = false; save(); }
      if (state.dailyDone) { notify("Tantangan harian sudah selesai. Kembali lagi besok!"); return; }
      dailyCorrect = false; dailyWrongAnswers = []; dailyFeedback = "Pilih jawaban terbaik."; navigate("daily");
    }
    function answerQuestion(index) {
      refreshLives();
      if (state.lives <= 0) { render(); return; }
      if (view === "quiz" && activeLevel) {
        if (quizCorrect) return;
        const question=activeLevel.questions[quizQuestionIndex];
        if (index === question.answer) {
          quizCorrect = true;
          const rewardKey = `${activeLevel.id}:${quizQuestionIndex}`;
          if (!state.questionRewards.includes(rewardKey)) {
            state.questionRewards.push(rewardKey);
            state.xp += 45;
            state.coins += 15;
            checkAchievements();
            save();
            quizFeedback = `Tepat! Hadiah +45 XP dan +15 koin. ${question.fact}`;
          } else {
            quizFeedback = "Tepat! Hadiah untuk soal ini sudah pernah diambil. " + question.fact;
          }
        }
        else {
          if (!quizWrongAnswers.includes(index)) {
            quizWrongAnswers.push(index);
            state.lives--;
            save();
          }
          quizFeedback = state.lives > 0 ? `Belum tepat. Jawaban ini ditandai merah. Nyawa tersisa ${state.lives}/5.` : "Belum tepat. Nyawa habis.";
        }
        render();
      } else if (view === "daily") {
        if (dailyCorrect) return;
        const question = DAILY[dailyIndex()];
        if (index === question[2]) {
          if (!state.dailyDone) {
            state.dailyStreak = state.lastDailyDate === dateKey(-1) ? state.dailyStreak + 1 : 1;
            state.lastDailyDate = dateKey();
            state.dailyDone = true; state.dailyDate = new Date().toISOString().slice(0,10);
            state.xp += 45; state.coins += 15; checkAchievements(); save();
          }
          dailyCorrect = true; dailyFeedback = "Benar! " + question[3] + ` Streak ${currentStreak()} hari. Hadiah +45 XP dan +15 koin.`;
        } else {
          if (!dailyWrongAnswers.includes(index)) {
            dailyWrongAnswers.push(index);
            state.lives--;
            save();
          }
          dailyFeedback = state.lives > 0 ? `Belum tepat. Jawaban ini ditandai merah. Nyawa tersisa ${state.lives}/5.` : "Belum tepat. Nyawa habis.";
        }
        render();
      }
    }
    function renderHome() {
      const completed = state.completed.length;
      const next = nextLevel();
      const progress = state.xp % 300;
      screen.innerHTML = `
        <section class="hero"><div class="hero-copy"><div class="eyebrow">Misi luar angkasa · 6 dunia · ${MAX_LEVELS} level unik</div><h1>Jelajahi alam semesta.</h1><p>Jadilah astronot muda, pecahkan teka-teki langit, temukan benda kosmik, dan buka wilayah baru. Progress tetap tersimpan di browser dan file lokal.</p><div class="hero-actions"><button class="primary" data-action="continue">${next ? `Lanjutkan · Level ${next.id}` : "Semua misi selesai"}</button><button data-view="missions">Lihat semua misi</button><button data-action="daily">${state.dailyDone ? "Tantangan harian selesai" : "Tantangan harian · +45 XP"}</button></div></div></section>
        ${lifeMeter()}${lifeRecovery()}
        <div class="grid stats"><article class="card stat"><span>LEVEL PEMAIN</span><strong>${playerLevel()}</strong><span>${rankName()}</span></article><article class="card stat"><span>MISI SELESAI</span><strong>${completed}/${MAX_LEVELS}</strong><span>Level berikutnya terbuka berurutan</span></article><article class="card stat"><span>BENDA DITEMUKAN</span><strong>${state.discoveries.length}/${OBJECTS.length}</strong><span>Koleksi observatorium</span></article><article class="card stat"><span>STREAK HARIAN</span><strong>${currentStreak()} hari</strong><span>${state.achievements.length}/${ACHIEVEMENTS.length} pencapaian</span></article></div>
        <div class="grid two-col"><section class="panel"><div class="eyebrow">Peringkat astronot</div><h2 style="margin-top:7px">${rankName()}</h2><p>${progress} / 300 XP menuju level pemain berikutnya</p><div class="progress"><i style="width:${progress/3}%"></i></div><div class="world-bars">${WORLDS.map((world,index)=>{const levels=LEVELS.filter(level=>level.worldIndex===index);const done=levels.filter(level=>state.completed.includes(level.id)).length;return `<div><div class="world-bar-head"><span>${world.name}</span><span>${done}/${levels.length}</span></div><div class="progress"><i style="width:${done/levels.length*100}%;background:${world.color}"></i></div></div>`}).join("")}</div></section>
        <section class="panel"><div class="eyebrow">Tantangan harian</div><h2 style="margin-top:7px">${DAILY[dailyIndex()][0]}</h2><p>Jawab satu soal astronomi setiap hari. Hadiah: 45 XP dan 15 koin. Streak saat ini: ${currentStreak()} hari.</p><button class="success" data-action="daily">${state.dailyDone ? "Sudah diselesaikan hari ini" : "Mulai tantangan"}</button><p class="muted" style="font-size:11px">Jaga streak dengan menyelesaikan tantangan setiap hari.</p></section></div>`;
    }
    function renderMissions() {
      const pathXs = [50,70,50,30,50];
      screen.innerHTML = `<div class="section-head"><div><div class="eyebrow">Jalur ekspedisi</div><h1>Pilih level</h1></div><p>${state.completed.length} / ${MAX_LEVELS} selesai</p></div>` + WORLDS.map((world,index)=>{
        const levels=LEVELS.filter(level=>level.worldIndex===index);
        const connectors=levels.slice(0,-1).map((level,levelIndex)=>{
          const x1=pathXs[levelIndex]*10, x2=pathXs[levelIndex+1]*10, y1=41+levelIndex*112, y2=y1+112, middle=(y1+y2)/2;
          return `<path class="path-line ${state.completed.includes(level.id)?"done":""}" d="M ${x1} ${y1} C ${x1} ${middle}, ${x2} ${middle}, ${x2} ${y2}"/>`;
        }).join("");
        const nodes=levels.map((level,levelIndex)=>{
          const done=state.completed.includes(level.id), canOpen=unlocked(level), current=!done&&nextLevel()?.id===level.id;
          const symbol=done?"✓":canOpen?"★":"🔒";
          const status=done?"Selesai":canOpen?`${level.difficulty} · 15 soal`:"Terkunci";
          return `<div class="path-node" style="left:${pathXs[levelIndex]}%;top:${levelIndex*112}px"><button class="level-node ${done?"done":""} ${current?"current":""} ${canOpen?"":"locked"}" data-action="mission" data-id="${level.id}" aria-label="Level ${level.id}: ${level.name}, 15 soal, ${status}" ${canOpen?"":"disabled"}><span class="node-symbol" aria-hidden="true">${symbol}</span><span class="node-number">${String(level.id).padStart(2,"0")}</span></button><span class="level-label">${level.name}</span><span class="level-status">${status}</span></div>`;
        }).join("");
        return `<section class="world-group panel"><div class="world-title"><h2 style="color:${world.color}">World ${index+1} — ${world.name}</h2><span>Level ${levels[0].id}–${levels[levels.length-1].id} · ${world.subtitle}</span></div><small class="muted">5 level · 15 soal per level</small><div class="level-path"><svg viewBox="0 0 1000 560" preserveAspectRatio="none" aria-hidden="true">${connectors}</svg>${nodes}</div></section>`;
      }).join("") + `<div class="level-legend"><span><i class="legend-current"></i> Level berikutnya</span><span><i class="legend-done"></i> Selesai</span><span><i></i> Terkunci</span></div>`;
    }
    function renderQuiz() {
      if (!activeLevel) { view="missions"; return renderMissions(); }
      const level=activeLevel;
      const question=level.questions[quizQuestionIndex];
      const nextAction=quizQuestionIndex===level.questions.length-1?"complete":"next-question";
      const nextLabel=quizQuestionIndex===level.questions.length-1?"Selesaikan level":"Soal berikutnya";
      screen.innerHTML=`<section class="panel quiz-box"><div class="quiz-meta"><span>WORLD ${level.worldIndex+1} · ${level.mode}</span><span>LEVEL ${String(level.id).padStart(2,"0")} · ${level.difficulty}</span><span>SOAL ${quizQuestionIndex+1}/${level.questions.length}</span></div><div class="progress" style="margin-top:12px"><i style="width:${(quizQuestionIndex+Number(quizCorrect))/level.questions.length*100}%"></i></div><div class="eyebrow" style="margin-top:18px">Briefing</div><h1>${level.name}</h1><div class="briefing"><p>${level.description}</p><p><strong>Tantangan:</strong> ${level.challenge}</p></div><p class="gold">Jawaban benar: +45 XP · +15 koin. Selesaikan misi: ${"★".repeat(level.stars)} bintang.</p>${lifeMeter()}${lifeRecovery()}<div class="question">${question.question}</div><div class="answers">${question.choices.map((choice,index)=>`<button class="answer ${quizWrongAnswers.includes(index)?"wrong":quizCorrect&&index===question.answer?"correct":""}" data-answer="${index}" ${quizCorrect||state.lives===0||quizWrongAnswers.includes(index)?"disabled":""}>${String.fromCharCode(65+index)}. ${choice}</button>`).join("")}</div><p class="feedback" style="color:${quizCorrect?"var(--green)":quizWrongAnswers.length?"#ff8291":"var(--muted)"}">${quizFeedback}</p><button class="${quizCorrect?"success":"primary"}" data-action="${quizCorrect?nextAction:"back"}">${quizCorrect?nextLabel:"Kembali ke jalur"}</button></section>`;
    }
    function renderDaily() {
      const question=DAILY[dailyIndex()];
      screen.innerHTML=`<section class="panel quiz-box"><div class="eyebrow">Daily Mission · streak ${currentStreak()} hari · hadiah 45 XP dan 15 koin</div><h1>Tantangan harian</h1>${lifeMeter()}${lifeRecovery()}<div class="question">${question[0]}</div><div class="answers">${question[1].map((choice,index)=>`<button class="answer ${dailyWrongAnswers.includes(index)?"wrong":dailyCorrect&&index===question[2]?"correct":""}" data-answer="${index}" ${dailyCorrect||state.lives===0||dailyWrongAnswers.includes(index)?"disabled":""}>${String.fromCharCode(65+index)}. ${choice}</button>`).join("")}</div><p class="feedback" style="color:${dailyCorrect?"var(--green)":dailyWrongAnswers.length?"#ff8291":"var(--muted)"}">${dailyFeedback}</p><button data-view="home">Kembali ke dashboard</button></section>`;
    }
    let mapCanvas=null, mapCtx=null, orbitCanvas=null, orbitCtx=null, orbitLast=0;
    function setupCanvas(canvas) {
      const rect=canvas.getBoundingClientRect(), ratio=window.devicePixelRatio||1;
      canvas.width=Math.max(1,Math.round(rect.width*ratio)); canvas.height=Math.max(1,Math.round(rect.height*ratio));
      const ctx=canvas.getContext("2d"); ctx.setTransform(ratio,0,0,ratio,0,0);
      return {ctx,width:rect.width,height:rect.height};
    }
    function mapPoint(x,y,width,height) {
      const scale=Math.min(width/1000,height/600)*mapZoom;
      return {x:width/2+(x-500)*scale+mapPanX,y:height/2+(y-300)*scale+mapPanY,scale};
    }
    function drawMap() {
      if (view!=="map"||!mapCanvas) return;
      const {ctx,width,height}=setupCanvas(mapCanvas);
      mapCtx=ctx; ctx.fillStyle="#050a15";ctx.fillRect(0,0,width,height);
      for(let i=0;i<120;i++){const x=(i*173+31)%width,y=(i*97+53)%height;ctx.fillStyle=`rgba(190,215,255,${.18+(i%5)*.11})`;ctx.fillRect(x,y,i%17===0?2:1,i%17===0?2:1);}
      const sun=mapPoint(180,300,width,height);
      [42,68,96,129,169,213,258,306].forEach(radius=>{ctx.beginPath();ctx.arc(sun.x,sun.y,radius*sun.scale,0,Math.PI*2);ctx.strokeStyle="#263954";ctx.lineWidth=1;ctx.stroke();});
      for(const object of OBJECTS){
        const point=mapPoint(object.x,object.y,width,height), selected=object.id===selectedObject;
        const radius=Math.max(3,object.kind==="Galaksi"?9:object.kind==="Bintang"||object.kind==="Black hole"?7:5);
        if(object.id==="sun"){const glow=ctx.createRadialGradient(point.x,point.y,2,point.x,point.y,26);glow.addColorStop(0,"#ffe7a4");glow.addColorStop(1,"#e8942b00");ctx.fillStyle=glow;ctx.beginPath();ctx.arc(point.x,point.y,26,0,Math.PI*2);ctx.fill();}
        ctx.beginPath();ctx.arc(point.x,point.y,radius+(selected?3:0),0,Math.PI*2);ctx.fillStyle=object.color;ctx.fill();
        if(selected){ctx.strokeStyle="#fff";ctx.lineWidth=1.5;ctx.stroke();}
        ctx.font="10px Segoe UI";ctx.fillStyle=state.discoveries.includes(object.id)?"#83dfb0":"#b9c9df";ctx.textAlign="center";ctx.fillText(object.name,point.x,point.y+radius+13);
      }
      animationFrame=requestAnimationFrame(drawMap);
    }
    function renderMapInfo() {
      const object=OBJECTS.find(item=>item.id===selectedObject)||OBJECTS[0];
      const found=state.discoveries.includes(object.id);
      const info=document.getElementById("map-info");
      if(!info)return;
      info.innerHTML=`<div class="eyebrow">${object.kind}</div><h2 style="margin-top:8px">${object.name}</h2><p class="map-fact">${object.fact}</p><p class="muted">${found?"Sudah masuk koleksi":"Belum ditemukan"}</p><button class="${found?"":"primary"}" data-action="discover" data-id="${object.id}" ${found?"disabled":""}>${found?"Sudah dikoleksi":"Temukan · +15 XP"}</button>`;
    }
    function renderMap() {
      screen.innerHTML=`<div class="section-head"><div><div class="eyebrow">Navigasi kosmik</div><h1>Peta langit</h1></div><p>Seret untuk geser · scroll untuk zoom · klik objek untuk memeriksa</p></div><div class="map-layout"><section><canvas id="star-map" aria-label="Peta interaktif benda langit"></canvas><div class="map-toolbar"><button data-action="map-zoom-out">− Zoom</button><button data-action="map-reset">Atur ulang peta</button><button data-action="map-zoom-in">+ Zoom</button></div></section><aside class="panel map-info" id="map-info"></aside></div>`;
      mapCanvas=document.getElementById("star-map"); renderMapInfo(); drawMap();
      mapCanvas.addEventListener("pointerdown",event=>{mapDragging={x:event.clientX,y:event.clientY,moved:false};mapCanvas.setPointerCapture(event.pointerId);mapCanvas.classList.add("dragging");});
      mapCanvas.addEventListener("pointermove",event=>{if(!mapDragging)return;const dx=event.clientX-mapDragging.x,dy=event.clientY-mapDragging.y;if(Math.abs(dx)+Math.abs(dy)>4)mapDragging.moved=true;if(mapDragging.moved){mapPanX+=dx;mapPanY+=dy;mapDragging.x=event.clientX;mapDragging.y=event.clientY;}});
      mapCanvas.addEventListener("pointerup",event=>{if(!mapDragging)return;const moved=mapDragging.moved;mapDragging=null;mapCanvas.classList.remove("dragging");if(moved)return;const rect=mapCanvas.getBoundingClientRect(),px=event.clientX-rect.left,py=event.clientY-rect.top;let nearest=null,dist=20;for(const object of OBJECTS){const p=mapPoint(object.x,object.y,rect.width,rect.height),d=Math.hypot(p.x-px,p.y-py);if(d<dist){dist=d;nearest=object;}}if(nearest){selectedObject=nearest.id;renderMapInfo();}});
      mapCanvas.addEventListener("wheel",event=>{event.preventDefault();mapZoom=Math.max(.55,Math.min(12,mapZoom+(event.deltaY<0?.25:-.25)));},{passive:false});
    }
    const PLANETS=[
      {id:"mercury",name:"Merkurius",a:.387,period:.241,e:.206,color:"#b5a691",radius:4,fact:"Planet terkecil; satu tahun sekitar 88 hari Bumi."},
      {id:"venus",name:"Venus",a:.723,period:.615,e:.007,color:"#e9be75",radius:6,fact:"Atmosfer tebal menghasilkan efek rumah kaca ekstrem."},
      {id:"earth",name:"Bumi",a:1,period:1,e:.017,color:"#539ff5",radius:6,fact:"Satu-satunya dunia yang diketahui memiliki kehidupan."},
      {id:"mars",name:"Mars",a:1.524,period:1.881,e:.094,color:"#e2674d",radius:5,fact:"Debu kaya oksida besi memberi Mars warna merah."},
      {id:"jupiter",name:"Jupiter",a:5.203,period:11.86,e:.049,color:"#d3ad85",radius:9,fact:"Planet terbesar; atmosfernya memiliki badai raksasa."},
      {id:"saturn",name:"Saturnus",a:9.537,period:29.46,e:.057,color:"#e0cc94",radius:8,fact:"Cincinnya terutama tersusun dari partikel es dan batuan."},
      {id:"uranus",name:"Uranus",a:19.191,period:84.01,e:.046,color:"#74ccd4",radius:7,fact:"Sumbu rotasinya miring hampir 98 derajat."},
      {id:"neptune",name:"Neptunus",a:30.07,period:164.8,e:.01,color:"#5b7eee",radius:7,fact:"Raksasa es jauh dengan angin sangat kencang."}
    ];
    function keplerPosition(planet,time) {
      const mean=(Math.PI*2*time/planet.period)%(Math.PI*2);let eccentric=mean;
      for(let i=0;i<7;i++)eccentric-=(eccentric-planet.e*Math.sin(eccentric)-mean)/(1-planet.e*Math.cos(eccentric));
      return {x:planet.a*(Math.cos(eccentric)-planet.e),y:planet.a*Math.sqrt(1-planet.e*planet.e)*Math.sin(eccentric)};
    }
    function drawOrbit(now=0) {
      if(view!=="orbit"||!orbitCanvas)return;
      const {ctx,width,height}=setupCanvas(orbitCanvas),dt=Math.min((now-orbitLast)/1000,.05)||0;orbitLast=now;
      if(!orbitPaused)simTime+=dt*orbitSpeed*.08;
      ctx.fillStyle="#050a15";ctx.fillRect(0,0,width,height);
      const cx=width/2,cy=height/2,scale=Math.min(width*.43,height*.43)/30.07*orbitZoom;
      for(const p of PLANETS){const a=p.a*scale,b=a*Math.sqrt(1-p.e*p.e),ex=cx-a*p.e;ctx.beginPath();ctx.ellipse(ex,cy,a,b,0,0,Math.PI*2);ctx.strokeStyle="#263954";ctx.lineWidth=1;ctx.stroke();}
      const sunGlow=ctx.createRadialGradient(cx,cy,2,cx,cy,22);sunGlow.addColorStop(0,"#fff1ae");sunGlow.addColorStop(.35,"#ffc450");sunGlow.addColorStop(1,"#ff9b2400");ctx.fillStyle=sunGlow;ctx.beginPath();ctx.arc(cx,cy,22,0,Math.PI*2);ctx.fill();
      ctx.beginPath();ctx.arc(cx,cy,7,0,Math.PI*2);ctx.fillStyle="#ffd16a";ctx.fill();
      for(const p of PLANETS){const pos=keplerPosition(p,simTime),x=cx+pos.x*scale,y=cy-pos.y*scale;ctx.beginPath();ctx.arc(x,y,p.radius,0,Math.PI*2);ctx.fillStyle=p.color;ctx.fill();if(p.id==="saturn"){ctx.beginPath();ctx.ellipse(x,y,p.radius*1.9,p.radius*.65,-.25,0,Math.PI*2);ctx.strokeStyle=p.color;ctx.stroke();}ctx.font="10px Segoe UI";ctx.fillStyle="#c6d3e8";ctx.textAlign="left";ctx.fillText(p.name,x+8,y-7);}
      const timeLabel=document.getElementById("orbit-time");if(timeLabel)timeLabel.textContent=`Simulasi ${simTime.toFixed(2)} tahun · ${orbitSpeed.toFixed(1)}×`;
      animationFrame=requestAnimationFrame(drawOrbit);
    }
    function renderOrbitInfo() {
      const planet=PLANETS.find(item=>item.id===selectedPlanet)||PLANETS[2], info=document.getElementById("orbit-info");
      if(!info)return;
      info.innerHTML=`<div class="eyebrow">Planet terpilih</div><h2 style="margin-top:7px">${planet.name}</h2><p>${planet.fact}</p><p class="muted">Sumbu semi-mayor: ${planet.a} AU<br>Periode orbit: ${planet.period} tahun<br>Eksentrisitas: ${planet.e.toFixed(3)}</p><div class="map-toolbar"><button data-action="orbit-toggle">${orbitPaused?"Lanjutkan":"Jeda"}</button><button data-action="orbit-slower">− Kecepatan</button><button data-action="orbit-faster">+ Kecepatan</button><button data-action="orbit-zoom-out">− Zoom</button><button data-action="orbit-zoom-reset">Atur ulang</button><button data-action="orbit-zoom-in">+ Zoom</button></div><label class="muted">Zoom orbit <input id="orbit-zoom" type="range" min=".5" max="12" step=".1" value="${orbitZoom}"></label><label class="muted">Kecepatan <input id="orbit-speed" type="range" min=".2" max="5" step=".1" value="${orbitSpeed}"></label><p class="muted" id="orbit-time">Simulasi ${simTime.toFixed(2)} tahun</p><div class="callout" style="margin-top:12px"><strong>Tiga hukum Kepler</strong><br>I · Orbit berbentuk elips dengan Matahari di satu fokus.<br>II · Luas yang disapu dalam waktu sama selalu sama.<br>III · T² sebanding dengan a³.</div>`;
      document.getElementById("orbit-speed").addEventListener("input",event=>{orbitSpeed=Number(event.target.value);});
      document.getElementById("orbit-zoom").addEventListener("input",event=>{orbitZoom=Number(event.target.value);});
    }
    function renderOrbit() {
      screen.innerHTML=`<div class="section-head"><div><div class="eyebrow">Hukum Kepler</div><h1>Orbit simulator</h1></div><p id="orbit-time">Simulasi ${simTime.toFixed(2)} tahun</p></div><div class="orbit-layout"><canvas id="orbit-view" aria-label="Orbit elips delapan planet"></canvas><aside class="panel" id="orbit-info"></aside></div><p class="muted">Model dua dimensi; jarak dan ukuran planet disederhanakan agar orbit luar tetap terlihat.</p>`;
      orbitCanvas=document.getElementById("orbit-view");renderOrbitInfo();drawOrbit(performance.now());
      orbitCanvas.addEventListener("click",event=>{const rect=orbitCanvas.getBoundingClientRect(),scale=Math.min(rect.width*.43,rect.height*.43)/30.07*orbitZoom,cx=rect.width/2,cy=rect.height/2;let nearest=null,distance=18;for(const p of PLANETS){const pos=keplerPosition(p,simTime),d=Math.hypot(cx+pos.x*scale-(event.clientX-rect.left),cy-pos.y*scale-(event.clientY-rect.top));if(d<distance){distance=d;nearest=p;}}if(nearest){selectedPlanet=nearest.id;renderOrbitInfo();}});
      orbitCanvas.addEventListener("wheel",event=>{event.preventDefault();orbitZoom=Math.max(.5,Math.min(12,orbitZoom+(event.deltaY<0?.25:-.25)));renderOrbitInfo();},{passive:false});
    }
    function renderLearn() {
      screen.innerHTML=`<div class="section-head"><div><div class="eyebrow">Ensiklopedia ekspedisi</div><h1>Belajar astronomi</h1></div><p>Fakta ringkas untuk mengiringi misi.</p></div><div class="grid article-grid">${ARTICLES.map((article,index)=>`<article class="card article"><div class="eyebrow">${String(index+1).padStart(2,"0")} · ASTRONOMI</div><h2 style="margin-top:8px">${article[0]}</h2><p>${article[1]}</p></article>`).join("")}</div>`;
    }
    function renderCollection() {
      screen.innerHTML=`<div class="section-head"><div><div class="eyebrow">Arsip astronot</div><h1>Koleksi benda langit</h1></div><p>${state.discoveries.length}/${OBJECTS.length} ditemukan</p></div><div class="grid collection-grid">${OBJECTS.map(object=>{const found=state.discoveries.includes(object.id);return `<article class="card collectible ${found?"":"locked"}"><span>${found?object.kind:"Belum ditemukan"}</span><strong>${found?object.name:"Objek misterius"}</strong><span>${found?object.fact:"Temukan dari peta atau hadiah misi."}</span></article>`}).join("")}</div>`;
    }
    function renderAchievements() {
      screen.innerHTML=`<div class="section-head"><div><div class="eyebrow">Lencana prestasi</div><h1>Pencapaian</h1></div><p>${state.achievements.length}/${ACHIEVEMENTS.length} terbuka</p></div><div class="grid achievement-grid">${ACHIEVEMENTS.map(item=>{const open=state.achievements.includes(item.id);return `<article class="card achievement ${open?"":"locked"}"><span>${open?"★ TERBUKA":"TERKUNCI"}</span><strong>${item.name}</strong><span>${item.description}</span></article>`}).join("")}</div>`;
    }
    function renderRanking() {
      screen.innerHTML=`<div class="section-head"><div><div class="eyebrow">Jalur karier</div><h1>Ranking astronom</h1></div><p>Level pemain ${playerLevel()} · ${rankName()}</p></div><div class="rank-list">${RANKS.map(([level,title],index)=>`<article class="rank-row ${title===rankName()?"current":""}"><div><strong>${String(index+1).padStart(2,"0")} · ${title}</strong><div class="muted" style="font-size:11px;margin-top:4px">Terbuka pada level pemain ${level}</div></div><span class="gold">${title===rankName()?"PANGKAT SAAT INI":playerLevel()>=level?"TERBUKA":"TERKUNCI"}</span></article>`).join("")}</div><div class="hero-actions"><button data-action="reset-progress">Hapus progress lokal</button></div>`;
    }
    function renderShop() {
      const oneDisabled = state.lives >= 5 || state.coins < 50;
      const fiveDisabled = state.lives >= 5 || state.coins < 250;
      screen.innerHTML = `<div class="section-head"><div><div class="eyebrow">Toko astronot</div><h1>Toko nyawa</h1></div><p>${lifeMeter()}</p></div>
        <div class="life-shop">
          <section class="shop-item"><h3>+1 Nyawa</h3><p>Tambah 1 nyawa, maksimal 5.</p><p class="gold">50 koin</p><button class="primary" data-action="buy-one-life" ${oneDisabled?"disabled":""}>Beli 1 nyawa</button></section>
          <section class="shop-item"><h3>+5 Nyawa</h3><p>Isi nyawa hingga penuh (maksimal 5).</p><p class="gold">250 koin</p><button class="primary" data-action="buy-five-lives" ${fiveDisabled?"disabled":""}>Beli 5 nyawa</button></section>
        </div>
        <p class="muted">Koin tersedia: ${state.coins}. Nyawa saat ini: ${state.lives}/5.</p>`;
    }
    function render() {
      refreshLives();
      updateProfile();
      document.querySelectorAll(".topnav button").forEach(button=>button.setAttribute("aria-current",button.dataset.view===view?"page":"false"));
      if(view==="home")renderHome();
      else if(view==="missions")renderMissions();
      else if(view==="quiz")renderQuiz();
      else if(view==="daily")renderDaily();
      else if(view==="map")renderMap();
      else if(view==="orbit")renderOrbit();
      else if(view==="learn")renderLearn();
      else if(view==="collection")renderCollection();
      else if(view==="achievements")renderAchievements();
      else if(view==="ranking")renderRanking();
      else if(view==="shop")renderShop();
    }
    document.addEventListener("click",event=>{
      const nav=event.target.closest("[data-view]");
      if(nav){navigate(nav.dataset.view);return;}
      const answer=event.target.closest("[data-answer]");
      if(answer){answerQuestion(Number(answer.dataset.answer));return;}
      const button=event.target.closest("[data-action]");
      if(!button)return;
      const id=button.dataset.id;
      switch(button.dataset.action){
        case "continue": {const next=nextLevel();if(next)openMission(next.id);else navigate("ranking");break;}
        case "mission": openMission(Number(id));break;
        case "complete": completeMission();break;
        case "next-question": if(activeLevel&&quizCorrect&&quizQuestionIndex<activeLevel.questions.length-1){quizQuestionIndex++;quizCorrect=false;quizWrongAnswers=[];quizFeedback="Pilih jawaban terbaik.";render();}break;
        case "buy-lives": buyLives(5);break;
        case "buy-one-life": buyLives(1);break;
        case "buy-five-lives": buyLives(5);break;
        case "back": activeLevel=null;navigate("missions");break;
        case "daily": beginDaily();break;
        case "discover": if(discover(id)){const object=OBJECTS.find(item=>item.id===id);notify(`${object.name} masuk koleksi! +15 XP dan +8 koin.`);render();}else notify("Objek ini sudah ada di koleksi.");break;
        case "map-zoom-in": mapZoom=Math.min(12,mapZoom+.5);break;
        case "map-zoom-out": mapZoom=Math.max(.55,mapZoom-.15);break;
        case "map-reset": mapZoom=1;mapPanX=0;mapPanY=0;break;
        case "orbit-zoom-in": orbitZoom=Math.min(12,orbitZoom+.5);renderOrbitInfo();break;
        case "orbit-zoom-out": orbitZoom=Math.max(.5,orbitZoom-.25);renderOrbitInfo();break;
        case "orbit-zoom-reset": orbitZoom=1;renderOrbitInfo();break;
        case "orbit-toggle": orbitPaused=!orbitPaused;renderOrbitInfo();break;
        case "orbit-slower": orbitSpeed=Math.max(.2,orbitSpeed-.4);renderOrbitInfo();break;
        case "orbit-faster": orbitSpeed=Math.min(5,orbitSpeed+.4);renderOrbitInfo();break;
        case "reset-progress": if(confirm("Hapus semua XP, misi, koleksi, dan pencapaian yang tersimpan di browser ini?")){state=emptyState();save();navigate("home");notify("Progress lokal sudah dihapus.");}break;
      }
    });
    window.addEventListener("resize",()=>{if(view==="map"){cancelAnimationFrame(animationFrame);animationFrame=requestAnimationFrame(drawMap);}if(view==="orbit"){cancelAnimationFrame(animationFrame);animationFrame=requestAnimationFrame(()=>drawOrbit(performance.now()));}});
    document.addEventListener("visibilitychange",()=>{if(document.hidden)cancelAnimationFrame(animationFrame);else if(view==="map")drawMap();else if(view==="orbit")drawOrbit(performance.now());});
    setInterval(()=>{if(refreshLives())render();},60000);
    const levelQuestionSets=new Set();
    const repeatedLevelQuestionSet=LEVELS.some(level=>{
      const key=level.questions.map(question=>question.question.trim().toLocaleLowerCase()).sort().join("|");
      if(levelQuestionSets.has(key))return true;
      levelQuestionSets.add(key);
      return false;
    });
    if(LEVELS.length!==30||LEVELS.some(level=>level.questions.length!==15||new Set(level.questions.map(question=>question.question)).size!==15)||repeatedLevelQuestionSet||WORLDS.length!==6||WORLD_LEVEL_COUNTS.some(count=>count!==5))notify("Pemeriksaan konten level gagal.");
    render();
    restoreServerProgress();
    const ambientButton = document.createElement("button");
    ambientButton.type = "button";
    ambientButton.id = "ambient-sound";
    ambientButton.setAttribute("aria-label", "Aktifkan backsound");
    ambientButton.title = "Aktifkan backsound";
    ambientButton.textContent = "🔇";
    ambientButton.style.cssText = "position:fixed;right:18px;bottom:18px;z-index:1000;width:48px;height:48px;padding:0;border-radius:50%;font-size:22px;border:1px solid #526b8e;background:#17243a;color:#fff;box-shadow:0 8px 24px #0008;cursor:pointer;";
    document.body.appendChild(ambientButton);
    let ambientContext=null, ambientGain=null, ambientPlaying=false;
    function createAmbientSound() {
      ambientContext = new (window.AudioContext || window.webkitAudioContext)();
      ambientGain = ambientContext.createGain();
      ambientGain.gain.value = 0;
      const filter = ambientContext.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 820;
      ambientGain.connect(filter);
      filter.connect(ambientContext.destination);
      const echo = ambientContext.createDelay(2);
      const feedback = ambientContext.createGain();
      const echoGain = ambientContext.createGain();
      echo.delayTime.value = .75;
      feedback.gain.value = .2;
      echoGain.gain.value = .18;
      filter.connect(echo);
      echo.connect(feedback);
      feedback.connect(echo);
      echo.connect(echoGain);
      echoGain.connect(ambientContext.destination);
      [55,82.41,110,164.81,220].forEach((frequency,index)=>{
        const oscillator = ambientContext.createOscillator();
        const voiceGain = ambientContext.createGain();
        oscillator.type = index===0||index===2?"sine":"triangle";
        oscillator.frequency.value = frequency;
        oscillator.detune.value = [-3,4,0,-4,3][index];
        voiceGain.gain.value = index===0?.34:.22;
        oscillator.connect(voiceGain);
        voiceGain.connect(ambientGain);
        oscillator.start();
      });
      const lfo = ambientContext.createOscillator();
      const lfoGain = ambientContext.createGain();
      lfo.frequency.value = 0.08;
      lfoGain.gain.value = 130;
      lfo.connect(lfoGain);
      lfoGain.connect(filter.frequency);
      lfo.start();
    }
    ambientButton.addEventListener("click", async ()=>{
      if(!ambientContext) createAmbientSound();
      await ambientContext.resume();
      ambientPlaying=!ambientPlaying;
      const now=ambientContext.currentTime;
      ambientGain.gain.cancelScheduledValues(now);
      ambientGain.gain.setValueAtTime(ambientGain.gain.value,now);
      ambientGain.gain.linearRampToValueAtTime(ambientPlaying?.18:0,now+.8);
      ambientButton.textContent=ambientPlaying?"🔊":"🔇";
      ambientButton.setAttribute("aria-label",ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound");
      ambientButton.title=ambientPlaying?"Nonaktifkan backsound":"Aktifkan backsound";
      localStorage.setItem("astronomyAmbientEnabled",ambientPlaying?"true":"false");
    });
  </script>
</body>
</html>
"""


ACCOUNT_WIDGET = r"""
<style>
  #account-open {
    position: fixed; left: 18px; bottom: 18px; z-index: 9998;
    display: flex; align-items: center;
    gap: 8px; max-width: 190px; padding: 7px 12px 7px 7px;
    border: 1px solid #6883a8; border-radius: 999px; background: #101c31;
    color: #eef4ff; font: 600 13px "Segoe UI",sans-serif; cursor: pointer;
    box-shadow: 0 5px 20px #0006;
  }
  #account-open img, #account-open .account-avatar {
    width: 30px; height: 30px; flex: 0 0 30px; border-radius: 50%; object-fit: cover;
  }
  #account-open .account-avatar, #account-photo-placeholder {
    display: grid; place-items: center; background: #263d5e; font-size: 17px;
  }
  #account-open [hidden], #account-dialog [hidden] { display: none !important; }
  #account-open-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  #account-dialog {
    width: min(440px,calc(100% - 28px)); max-width: none; padding: 24px;
    border: 1px solid #526b8e; border-radius: 20px; background: #0c1527;
    color: #eef4ff; font: 14px "Segoe UI",sans-serif; box-shadow: 0 20px 70px #000b;
  }
  #account-dialog::backdrop { background: #020611bd; backdrop-filter: blur(5px); }
  #account-dialog h2 { margin: 0 0 8px; font-size: 22px; }
  #account-dialog p { color: #aabbd2; line-height: 1.55; }
  #account-dialog button, #account-dialog .account-upload {
    min-height: 40px; padding: 9px 14px; border: 1px solid #526b8e;
    border-radius: 11px; background: #17243a; color: #eef4ff; cursor: pointer;
    font: 600 13px "Segoe UI",sans-serif;
  }
  #account-dialog .account-close { float: right; width: 38px; min-height: 38px; padding: 0; font-size: 20px; }
  #account-dialog .account-row { display: flex; align-items: center; gap: 15px; margin: 22px 0; }
  #account-photo, #account-photo-placeholder { width: 72px; height: 72px; border-radius: 50%; object-fit: cover; }
  #account-photo-placeholder { font-size: 30px; }
  #account-info { min-width: 0; }
  #account-name { display: block; overflow-wrap: anywhere; font-size: 16px; font-weight: 700; }
  #account-username { display: block; overflow-wrap: anywhere; color: #aabbd2; font-size: 12px; margin-top: 5px; }
  #account-display-name { width: 100%; margin: 6px 0 12px; padding: 10px; border: 1px solid #526b8e; border-radius: 9px; background: #101c31; color: #eef4ff; font: 14px "Segoe UI",sans-serif; }
  .account-name-label { display: block; color: #c4d2e6; font-size: 12px; }
  #account-status { min-height: 24px; margin: 12px 0; color: #aabbd2; font-size: 12px; overflow-wrap: anywhere; }
  #account-signout { margin-left: 8px; }
  #account-dialog .account-upload { display: inline-flex; align-items: center; }
  #account-photo-file { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0,0,0,0); }
  #local-auth-form label { display: block; margin: 12px 0 5px; color: #c4d2e6; font-size: 12px; }
  #local-auth-form input { width: 100%; padding: 10px; border: 1px solid #526b8e; border-radius: 9px; background: #101c31; color: #eef4ff; font: 14px "Segoe UI",sans-serif; }
  #local-auth-toggle { margin-left: 8px; }
  @media (max-width: 560px) { #account-open { left: 10px; bottom: 12px; } }
</style>
<button id="account-open" type="button" aria-haspopup="dialog" aria-controls="account-dialog">
  <span class="account-avatar" id="account-open-placeholder" aria-hidden="true">👤</span>
  <img id="account-open-photo" alt="" hidden>
  <span id="account-open-name">Create Account</span>
</button>
<dialog id="account-dialog" aria-labelledby="account-title">
  <button class="account-close" id="account-close" type="button" aria-label="Tutup">×</button>
  <h2 id="account-title">Pengaturan akun</h2>
  <p id="account-status" role="status">Memeriksa status akun…</p>
  <section id="account-signed-out">
    <form id="local-auth-form">
      <label id="local-auth-heading" for="local-username">Email atau nama pengguna</label>
      <input id="local-username" type="text" minlength="3" maxlength="254" autocomplete="username" required placeholder="Email atau nama pengguna">
      <label for="local-password">Kata sandi</label>
      <input id="local-password" type="password" minlength="8" maxlength="128" autocomplete="current-password" required placeholder="Minimal 8 karakter">
      <div id="local-display-name-row" hidden>
        <label for="local-display-name">Nama tampilan</label>
        <input id="local-display-name" type="text" maxlength="32" autocomplete="nickname" placeholder="Nama yang ditampilkan">
      </div>
      <p><button id="local-auth-submit" type="submit">Masuk</button><button id="local-auth-toggle" type="button">Buat akun baru</button></p>
    </form>
  </section>
  <section id="account-signed-in" hidden>
    <div class="account-row">
      <span id="account-photo-placeholder" aria-hidden="true">👤</span>
      <img id="account-photo" alt="Foto profil" hidden>
      <div id="account-info"><span id="account-name"></span><span id="account-username"></span></div>
    </div>
    <label class="account-name-label" for="account-display-name">Nama tampilan</label>
    <input id="account-display-name" type="text" maxlength="32" autocomplete="nickname" placeholder="Tulis nama akunmu">
    <button id="account-save-name" type="button">Simpan nama</button>
    <label class="account-upload" for="account-photo-file">Pilih foto profil</label>
    <input id="account-photo-file" type="file" accept="image/png,image/jpeg,image/webp">
    <button id="account-signout" type="button">Keluar</button>
  </section>
</dialog>
<script>
(() => {
  const dialog = document.getElementById("account-dialog");
  const status = document.getElementById("account-status");
  const signedOut = document.getElementById("account-signed-out");
  const signedIn = document.getElementById("account-signed-in");
  const authForm = document.getElementById("local-auth-form");
  let authMode = "register";
  const setStatus = message => { status.textContent = message; };
  const renderAuthMode = () => {
    const registering = authMode === "register";
    document.getElementById("local-auth-submit").textContent = registering ? "Daftar dan masuk" : "Masuk";
    document.getElementById("local-auth-toggle").textContent = registering ? "Sudah punya akun? Masuk" : "Buat akun baru";
    document.getElementById("local-display-name-row").hidden = !registering;
    document.getElementById("local-password").autocomplete = registering ? "new-password" : "current-password";
  };
  const setUser = user => {
    signedOut.hidden = Boolean(user);
    signedIn.hidden = !user;
    document.getElementById("account-open-name").textContent = user ? user.name : "Create Account";
    document.getElementById("account-name").textContent = user ? user.name : "";
    document.getElementById("account-username").textContent = user
      ? user.username.includes("@") ? user.username : `@${user.username}`
      : "";
    document.getElementById("account-display-name").value = user ? user.name : "";
    const hasPhoto = Boolean(user && user.photo);
    document.getElementById("account-photo").hidden = !hasPhoto;
    document.getElementById("account-photo-placeholder").hidden = hasPhoto;
    document.getElementById("account-open-photo").hidden = !hasPhoto;
    document.getElementById("account-open-placeholder").hidden = hasPhoto;
    if (hasPhoto) {
      const source = `/api/account/photo?v=${Date.now()}`;
      document.getElementById("account-photo").src = source;
      document.getElementById("account-open-photo").src = source;
    }
    if (user) setStatus("Akun lokal tersambung. Nama tampilan dan foto profil bisa diatur di sini.");
  };
  const loadAccount = async () => {
    const response = await fetch("/api/account", {cache:"no-store"});
    if (!response.ok) throw new Error("Status akun tidak dapat dimuat.");
    const result = await response.json();
    setUser(result.authenticated ? result.user : null);
    return result.authenticated;
  };
  document.getElementById("account-open").addEventListener("click", async () => {
    dialog.showModal();
    authMode = "register";
    renderAuthMode();
    setStatus("Memeriksa status akun…");
    try {
      const authenticated = await loadAccount();
      if (!authenticated) setStatus("Buat akun lokal baru, atau pilih masuk jika sudah punya akun.");
    }
    catch (error) { setStatus(error.message); }
  });
  document.getElementById("account-close").addEventListener("click", () => dialog.close());
  document.getElementById("local-auth-toggle").addEventListener("click", () => {
    authMode = authMode === "login" ? "register" : "login";
    renderAuthMode();
    setStatus(authMode === "register" ? "Buat nama pengguna dan kata sandi baru." : "Masuk ke akun lokalmu.");
  });
  authForm.addEventListener("submit", async event => {
    event.preventDefault();
    const username = document.getElementById("local-username").value.trim();
    const password = document.getElementById("local-password").value;
    const name = document.getElementById("local-display-name").value.trim() || username;
    const registering = authMode === "register";
    try {
      setStatus(registering ? "Membuat akun lokal…" : "Memeriksa akun…");
      const response = await fetch(registering ? "/api/auth/register" : "/api/auth/login", {
        method:"POST", credentials:"same-origin", headers:{"Content-Type":"application/json"},
        body:JSON.stringify(registering ? {username,password,name} : {username,password})
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Login gagal.");
      document.getElementById("local-password").value = "";
      await loadAccount();
      window.dispatchEvent(new Event("cosmic-account-changed"));
      setStatus(registering ? "Akun berhasil dibuat dan kamu sudah masuk." : "Berhasil masuk ke akun lokal.");
    } catch (error) { setStatus(error.message); }
  });
  renderAuthMode();
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  document.getElementById("account-signout").addEventListener("click", async () => {
    try {
      const response = await fetch("/api/auth/logout", {method:"POST", credentials:"same-origin"});
      if (!response.ok) throw new Error("Tidak dapat keluar dari akun.");
      setUser(null);
      window.dispatchEvent(new Event("cosmic-account-changed"));
      setStatus("Kamu sudah keluar dari akun.");
    } catch (error) { setStatus(error.message); }
  });
  document.getElementById("account-save-name").addEventListener("click", async () => {
    const name = document.getElementById("account-display-name").value.trim();
    if (!name || name.length > 32) {
      setStatus("Nama tampilan harus berisi 1 sampai 32 karakter.");
      return;
    }
    try {
      setStatus("Menyimpan nama akun…");
      const response = await fetch("/api/account/profile", {
        method:"POST", credentials:"same-origin", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({name})
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Nama akun gagal disimpan.");
      await loadAccount();
      setStatus("Nama akun berhasil diperbarui.");
    } catch (error) { setStatus(error.message); }
  });
  document.getElementById("account-photo-file").addEventListener("change", async event => {
    const file = event.target.files && event.target.files[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      setStatus("Ukuran foto maksimal 2 MB.");
      event.target.value = "";
      return;
    }
    try {
      const dataUrl = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(new Error("Foto tidak dapat dibaca."));
        reader.readAsDataURL(file);
      });
      setStatus("Menyimpan foto profil…");
      const response = await fetch("/api/account/photo", {
        method:"POST", credentials:"same-origin", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({dataUrl})
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Foto profil gagal disimpan.");
      await loadAccount();
    } catch (error) { setStatus(error.message); }
    finally { event.target.value = ""; }
  });
  loadAccount().catch(error => setStatus(error.message));
})();
</script>
"""


def account_widget():
    return ACCOUNT_WIDGET


MUSIC_WIDGET = r"""
<style>
  #music-dialog { width: min(460px,calc(100% - 28px)); max-width: none; padding: 22px; border: 1px solid #526b8e; border-radius: 18px; background: #0c1527; color: #eef4ff; font: 14px "Segoe UI",sans-serif; box-shadow: 0 20px 70px #000b; }
  #music-dialog::backdrop { background: #020611bd; backdrop-filter: blur(5px); }
  #music-dialog h2 { margin: 0 0 8px; font-size: 20px; }
  #music-dialog p { color: #aabbd2; line-height: 1.5; }
  #music-dialog button, #music-player-dock button { min-height: 40px; padding: 9px 13px; border: 1px solid #526b8e; border-radius: 10px; background: #17243a; color: #eef4ff; cursor: pointer; font: 600 13px "Segoe UI",sans-serif; }
  #music-close { float: right; width: 36px; min-height: 36px; padding: 0; font-size: 20px; }
  #music-options { display: grid; gap: 9px; margin-top: 18px; }
  #music-options button { text-align: left; }
  #music-upload-file { display: block; width: 100%; margin: 12px 0; color: #c4d2e6; }
  #music-status { min-height: 22px; font-size: 12px; }
  #music-library { display: grid; gap: 8px; margin-top: 14px; }
  .music-track-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 9px; border: 1px solid #344964; border-radius: 10px; }
  .music-track-name { min-width: 0; overflow-wrap: anywhere; color: #eef4ff; font-size: 12px; }
  .music-track-actions { display: flex; flex: 0 0 auto; gap: 6px; }
  #music-dialog .music-track-actions button { min-height: 32px; padding: 5px 8px; font-size: 11px; }
  #music-player-dock { position: fixed; right: 18px; bottom: 76px; z-index: 9997; width: min(390px,calc(100% - 28px)); padding: 13px; border: 1px solid #526b8e; border-radius: 16px; background: linear-gradient(145deg,#101d33,#0a1221); color: #eef4ff; box-shadow: 0 12px 36px #000b; font: 600 12px "Segoe UI",sans-serif; }
  #music-player-dock[hidden] { display: none; }
  #music-player-dock header { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; }
  #music-player-actions { display: flex; flex: 0 0 auto; gap: 6px; }
  #music-player-title { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #dceaff; }
  #music-player-dock button { min-height: 32px; padding: 4px 10px; }
  #music-player-controls { display: grid; grid-template-columns: 36px 38px minmax(40px,1fr) 38px 28px; align-items: center; gap: 8px; }
  #music-player-toggle { width: 36px; height: 36px; padding: 0 !important; border-radius: 50% !important; background: #315a91 !important; font-size: 15px !important; }
  #music-player-time, #music-player-duration { color: #b7c8df; font-size: 11px; font-variant-numeric: tabular-nums; text-align: center; }
  #music-player-seek { width: 100%; height: 5px; margin: 0; accent-color: #81b9ff; cursor: pointer; }
  #music-player-volume { width: 28px; padding: 0; border: 0 !important; background: transparent !important; font-size: 15px !important; }
  #music-audio { display: none; }
  @media (max-width: 420px) { #music-player-dock { right: 10px; bottom: 68px; } }
</style>
<dialog id="music-dialog" aria-labelledby="music-title">
  <button id="music-close" type="button" aria-label="Tutup">×</button>
  <h2 id="music-title">Pilih backsound</h2>
  <p>Gunakan backsound bawaan atau tambahkan musik yang sudah ada di komputermu.</p>
  <div id="music-options">
    <button type="button" data-music-source="builtin">1. Bawaan · Space ambient</button>
    <button type="button" data-music-source="local">2. Pilih musik dari File Explorer</button>
  </div>
  <section id="music-upload-panel" hidden>
    <p>Tambahkan MP3, WAV, OGG, WebM, M4A, MP4, AAC, OPUS, atau FLAC (maksimal 20 MB per file).</p>
    <input id="music-upload-file" type="file" accept=".mp3,.wav,.ogg,.webm,.m4a,.mp4,.aac,.opus,.flac,audio/*">
    <button id="music-upload" type="button">Masukkan musik ke aplikasi</button>
    <div id="music-library" aria-live="polite"></div>
  </section>
  <p id="music-status" role="status"></p>
</dialog>
<aside id="music-player-dock" hidden aria-label="Pemutar backsound">
  <header>
    <span id="music-player-title">Backsound</span>
    <span id="music-player-actions">
      <button id="music-player-stop" type="button">Berhenti</button>
      <button id="music-player-close" type="button">Sembunyikan</button>
    </span>
  </header>
  <div id="music-player-controls">
    <button id="music-player-toggle" type="button" aria-label="Jeda musik">Ⅱ</button>
    <span id="music-player-time">0:00</span>
    <input id="music-player-seek" type="range" min="0" max="1000" value="0" aria-label="Posisi pemutaran">
    <span id="music-player-duration">0:00</span>
    <button id="music-player-volume" type="button" aria-label="Bisukan musik" title="Bisukan musik">🔊</button>
  </div>
  <audio id="music-audio" preload="none"></audio>
</aside>
<script>
(() => {
  const speaker = document.getElementById("ambient-sound");
  if (!speaker) return;
  const dialog = document.getElementById("music-dialog");
  const status = document.getElementById("music-status");
  const uploadPanel = document.getElementById("music-upload-panel");
  const uploadInput = document.getElementById("music-upload-file");
  const library = document.getElementById("music-library");
  const playerDock = document.getElementById("music-player-dock");
  const audio = document.getElementById("music-audio");
  const playerToggle = document.getElementById("music-player-toggle");
  const seek = document.getElementById("music-player-seek");
  const playerTime = document.getElementById("music-player-time");
  const playerDuration = document.getElementById("music-player-duration");
  const volumeButton = document.getElementById("music-player-volume");
  let localMusicPlaying = false;
  let activeTrackId = null;
  let builtinPlaying = speaker.textContent.trim() === "🔊";
  let pendingClick = null;
  const toggleBuiltin = () => {
    builtinPlaying = !builtinPlaying;
    speaker.click();
  };
  const setSpeakerState = active => {
    speaker.textContent = active ? "🔊" : "🔇";
    speaker.setAttribute("aria-label", active ? "Nonaktifkan backsound" : "Aktifkan backsound");
    speaker.title = active ? "Nonaktifkan backsound" : "Aktifkan backsound";
  };
  const formatTime = seconds => {
    if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
    const minutes = Math.floor(seconds / 60);
    return `${minutes}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
  };
  const updatePlayerProgress = () => {
    const duration = audio.duration;
    playerTime.textContent = formatTime(audio.currentTime);
    playerDuration.textContent = formatTime(duration);
    seek.value = Number.isFinite(duration) && duration > 0
      ? String(Math.round(audio.currentTime / duration * 1000))
      : "0";
  };
  const stopLocalMusic = () => {
    localMusicPlaying = false;
    activeTrackId = null;
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    playerDock.hidden = true;
    setSpeakerState(builtinPlaying);
  };
  const openChooser = () => {
    uploadPanel.hidden = true;
    status.textContent = "";
    dialog.showModal();
  };
  const playTrack = async track => {
    if (builtinPlaying) toggleBuiltin();
    audio.src = `/api/music/${encodeURIComponent(track.id)}`;
    audio.load();
    document.getElementById("music-player-title").textContent = `Backsound · ${track.name}`;
    playerDock.hidden = true;
    activeTrackId = track.id;
    try {
      await audio.play();
      localMusicPlaying = true;
      setSpeakerState(true);
      status.textContent = `Memutar ${track.name}.`;
    } catch (error) {
      localMusicPlaying = false;
      setSpeakerState(builtinPlaying);
      status.textContent = `Musik tidak dapat diputar: ${error.message}`;
    }
  };
  const loadLibrary = async () => {
    const response = await fetch("/api/music", {cache:"no-store"});
    const result = await response.json();
    if (response.status === 401) {
      library.replaceChildren();
      status.textContent = "Masuk atau buat akun terlebih dahulu untuk menambahkan musik.";
      document.getElementById("account-open").click();
      return;
    }
    if (!response.ok) throw new Error(result.error || "Daftar musik tidak dapat dimuat.");
    library.replaceChildren();
    if (!result.tracks.length) {
      const empty = document.createElement("p");
      empty.textContent = "Belum ada musik. Pilih file yang sudah diunduh untuk menambahkannya.";
      library.appendChild(empty);
      return;
    }
    for (const track of result.tracks) {
      const row = document.createElement("div");
      row.className = "music-track-row";
      const name = document.createElement("span");
      name.className = "music-track-name";
      name.textContent = track.name;
      const actions = document.createElement("span");
      actions.className = "music-track-actions";
      const play = document.createElement("button");
      play.type = "button";
      play.textContent = "Putar";
      play.addEventListener("click", () => playTrack(track));
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Hapus";
      remove.setAttribute("aria-label", `Hapus ${track.name}`);
      remove.addEventListener("click", async () => {
        try {
          const result = await fetch(`/api/music/${encodeURIComponent(track.id)}`, {method:"DELETE"});
          const data = await result.json();
          if (!result.ok) throw new Error(data.error || "Musik gagal dihapus.");
          if (activeTrackId === track.id) stopLocalMusic();
          await loadLibrary();
        } catch (error) { status.textContent = error.message; }
      });
      actions.append(play, remove);
      row.append(name, actions);
      library.appendChild(row);
    }
  };
  speaker.addEventListener("click", event => {
    if (event.detail > 1) {
      if (pendingClick !== null) window.clearTimeout(pendingClick);
      pendingClick = null;
      event.preventDefault();
      event.stopImmediatePropagation();
      openChooser();
      return;
    }
    if (event.detail === 1 && localMusicPlaying) {
      event.preventDefault();
      event.stopImmediatePropagation();
      pendingClick = window.setTimeout(() => {
        pendingClick = null;
        playerDock.hidden = !playerDock.hidden;
      }, 280);
      return;
    }
    if (event.detail === 1 && activeTrackId !== null) {
      event.preventDefault();
      event.stopImmediatePropagation();
      playerDock.hidden = !playerDock.hidden;
      return;
    }
    if (event.detail === 1) builtinPlaying = !builtinPlaying;
  }, true);
  document.getElementById("music-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  document.getElementById("music-player-close").addEventListener("click", () => { playerDock.hidden = true; });
  document.getElementById("music-player-stop").addEventListener("click", stopLocalMusic);
  audio.addEventListener("play", () => {
    localMusicPlaying = true;
    playerToggle.textContent = "Ⅱ";
    playerToggle.setAttribute("aria-label", "Jeda musik");
    setSpeakerState(true);
  });
  audio.addEventListener("pause", () => {
    playerToggle.textContent = "▶";
    playerToggle.setAttribute("aria-label", "Putar musik");
    if (localMusicPlaying) {
      localMusicPlaying = false;
      setSpeakerState(builtinPlaying);
    }
  });
  audio.addEventListener("ended", () => {
    localMusicPlaying = false;
    playerToggle.textContent = "▶";
    playerToggle.setAttribute("aria-label", "Putar musik");
    setSpeakerState(builtinPlaying);
  });
  audio.addEventListener("timeupdate", updatePlayerProgress);
  audio.addEventListener("loadedmetadata", updatePlayerProgress);
  audio.addEventListener("durationchange", updatePlayerProgress);
  playerToggle.addEventListener("click", async () => {
    if (audio.paused) {
      try {
        await audio.play();
      } catch (error) {
        status.textContent = `Musik tidak dapat diputar: ${error.message}`;
      }
    } else {
      audio.pause();
    }
  });
  seek.addEventListener("input", () => {
    if (Number.isFinite(audio.duration) && audio.duration > 0) {
      audio.currentTime = Number(seek.value) / 1000 * audio.duration;
      updatePlayerProgress();
    }
  });
  volumeButton.addEventListener("click", () => {
    audio.muted = !audio.muted;
    volumeButton.textContent = audio.muted ? "🔇" : "🔊";
    volumeButton.setAttribute("aria-label", audio.muted ? "Nyalakan suara musik" : "Bisukan musik");
    volumeButton.title = audio.muted ? "Nyalakan suara musik" : "Bisukan musik";
  });
  document.querySelectorAll("[data-music-source]").forEach(button => {
    button.addEventListener("click", async () => {
      if (button.dataset.musicSource === "builtin") {
        stopLocalMusic();
        if (!builtinPlaying) toggleBuiltin();
        status.textContent = "Backsound bawaan Space ambient dipilih.";
        dialog.close();
        return;
      }
      try {
        const response = await fetch("/api/account", {cache:"no-store"});
        if (!response.ok) throw new Error("Status akun tidak dapat dimuat.");
        const account = await response.json();
        if (!account.authenticated) {
          dialog.close();
          document.getElementById("account-open").click();
          return;
        }
      } catch (error) {
        status.textContent = error.message;
        return;
      }
      uploadPanel.hidden = false;
      status.textContent = "Musik yang ditambahkan hanya tersedia di akunmu.";
      loadLibrary().catch(error => { status.textContent = error.message; });
    });
  });
  window.addEventListener("cosmic-account-changed", async () => {
    try {
      const response = await fetch("/api/account", {cache:"no-store"});
      if (!response.ok) throw new Error("Status akun tidak dapat dimuat.");
      const result = await response.json();
      if (!result.authenticated) {
        stopLocalMusic();
        library.replaceChildren();
        uploadInput.value = "";
      } else if (!uploadPanel.hidden) {
        await loadLibrary();
      }
    } catch (error) { status.textContent = error.message; }
  });
  document.getElementById("music-upload").addEventListener("click", async () => {
    try {
      const accountResponse = await fetch("/api/account", {cache:"no-store"});
      if (!accountResponse.ok) throw new Error("Status akun tidak dapat dimuat.");
      const account = await accountResponse.json();
      if (!account.authenticated) {
        status.textContent = "Masuk atau buat akun terlebih dahulu untuk menambahkan musik.";
        document.getElementById("account-open").click();
        return;
      }
    } catch (error) {
      status.textContent = error.message;
      return;
    }
    const file = uploadInput.files && uploadInput.files[0];
    if (!file) {
      status.textContent = "Pilih file musik terlebih dahulu.";
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      status.textContent = "Ukuran file maksimal 20 MB.";
      return;
    }
    const extension = file.name.split(".").pop().toLowerCase();
    const contentTypes = {
      mp3:"audio/mpeg", wav:"audio/wav", ogg:"audio/ogg", m4a:"audio/mp4",
      webm:"audio/webm", mp4:"audio/mp4", aac:"audio/aac", opus:"audio/ogg", flac:"audio/flac"
    };
    if (!contentTypes[extension]) {
      status.textContent = "Format harus MP3, WAV, OGG, WebM, M4A, MP4, AAC, OPUS, atau FLAC.";
      return;
    }
    try {
      status.textContent = "Memasukkan musik ke aplikasi…";
      const response = await fetch("/api/music", {
        method:"POST",
        headers:{"Content-Type":contentTypes[extension],"X-Music-Filename":encodeURIComponent(file.name)},
        body:await file.arrayBuffer()
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Musik gagal dimasukkan.");
      uploadInput.value = "";
      await loadLibrary();
      status.textContent = `${file.name} berhasil ditambahkan.`;
    } catch (error) { status.textContent = error.message; }
  });
})();
</script>
"""


def _read_music_library():
    try:
        tracks = json.loads(MUSIC_INDEX_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Daftar musik tidak dapat dibaca: {error}") from error
    if not isinstance(tracks, list):
        raise RuntimeError("Format daftar musik tidak valid.")
    for track in tracks:
        if (
            not isinstance(track, dict)
            or not isinstance(track.get("id"), str)
            or len(track["id"]) != 32
            or any(character not in "0123456789abcdef" for character in track["id"])
            or not isinstance(track.get("extension"), str)
            or track.get("extension") not in MUSIC_FORMATS
            or not isinstance(track.get("name"), str)
            or not track["name"]
            or len(track["name"]) > 180
            or type(track.get("size")) is not int
            or not 1 <= track["size"] <= MAX_MUSIC_SIZE
            or (
                "account_id" in track
                and (
                    not isinstance(track["account_id"], str)
                    or not re.fullmatch(r"[a-f0-9]{32}", track["account_id"])
                )
            )
        ):
            raise RuntimeError("Data lagu di daftar musik tidak valid.")
    return tracks


def _write_music_library(tracks):
    temporary_path = MUSIC_INDEX_PATH.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(tracks, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_path.replace(MUSIC_INDEX_PATH)


def _valid_music_audio(extension, data):
    if extension == ".mp3":
        return data.startswith(b"ID3") or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0)
    if extension == ".wav":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    if extension in (".ogg", ".opus"):
        return data.startswith(b"OggS")
    if extension == ".webm":
        return data.startswith(b"\x1aE\xdf\xa3")
    if extension == ".m4a":
        return len(data) >= 12 and data[4:8] == b"ftyp"
    if extension == ".mp4":
        return len(data) >= 12 and data[4:8] == b"ftyp"
    if extension == ".aac":
        return len(data) > 1 and data[0] == 0xFF and data[1] & 0xF6 == 0xF0
    if extension == ".flac":
        return data.startswith(b"fLaC")
    return False


def _is_valid_question_reward(value):
    if not isinstance(value, str) or len(value) > 5 or re.fullmatch(r"[0-9]+:[0-9]+", value) is None:
        return False
    level, question_index = (int(part) for part in value.split(":"))
    return (
        f"{level}:{question_index}" == value
        and 1 <= level <= MAX_GAME_LEVELS
        and 0 <= question_index < QUESTIONS_PER_LEVEL
    )


def _read_account_store():
    try:
        store = json.loads(ACCOUNT_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"users": {}, "sessions": {}}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Data akun tidak dapat dibaca: {error}") from error
    if not isinstance(store, dict) or not isinstance(store.get("users"), dict) or not isinstance(store.get("sessions"), dict):
        raise RuntimeError("Format data akun tidak valid.")
    return store


def _write_account_store(store):
    temporary_path = ACCOUNT_PATH.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_path.replace(ACCOUNT_PATH)


def _normalize_username(value):
    if not isinstance(value, str):
        raise ValueError("Nama pengguna tidak valid.")
    username = value.strip()
    email_pattern = r"[A-Za-z0-9_%+-]+(?:\.[A-Za-z0-9_%+-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+"
    if len(username) <= 254 and re.fullmatch(email_pattern, username):
        return username.casefold()
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,32}", username):
        raise ValueError("Gunakan nama pengguna 3–32 karakter atau alamat email yang valid.")
    return username.casefold()


def _validate_password(value):
    if not isinstance(value, str) or not 8 <= len(value) <= 128:
        raise ValueError("Kata sandi harus berisi 8–128 karakter.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("Kata sandi berisi karakter yang tidak valid.") from error
    return value


def _password_hash(password, salt):
    return pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS)


def _issue_session(store, user_id):
    session_token = secrets.token_urlsafe(32)
    session_key = sha256(session_token.encode("utf-8")).hexdigest()
    store["sessions"][session_key] = {
        "user_id": user_id,
        "expires_at": int(time.time()) + SESSION_MAX_AGE,
    }
    return f"cosmic_session={session_token}; HttpOnly; SameSite=Lax; Path=/; Max-Age={SESSION_MAX_AGE}"


class VisualizerHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, data, headers=None):
        content = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(content)

    def _same_origin(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        try:
            parsed = urlsplit(origin)
        except ValueError:
            return False
        return parsed.scheme == "http" and parsed.netloc.lower() == self.headers.get("Host", "").lower()

    def _read_json_body(self, maximum_size):
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            self._send_json(415, {"error": "Content-Type harus application/json."})
            return None
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Content-Length tidak valid."})
            return None
        if content_length <= 0 or content_length > maximum_size:
            self._send_json(413, {"error": "Ukuran permintaan tidak valid."})
            return None
        try:
            body = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            self._send_json(400, {"error": f"JSON tidak valid: {error}"})
            return None
        if not isinstance(body, dict):
            self._send_json(400, {"error": "Permintaan harus berupa objek JSON."})
            return None
        return body

    def _authenticated_user(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        session_cookie = cookie.get("cosmic_session")
        if session_cookie is None or not session_cookie.value:
            return None
        session_key = sha256(session_cookie.value.encode("utf-8")).hexdigest()
        with ACCOUNT_LOCK:
            store = _read_account_store()
            session = store["sessions"].get(session_key)
            if not isinstance(session, dict) or type(session.get("expires_at")) is not int or session["expires_at"] <= int(time.time()):
                return None
            user_id = session.get("user_id")
            user = store["users"].get(user_id) if isinstance(user_id, str) else None
            if (
                not isinstance(user_id, str)
                or not re.fullmatch(r"[a-f0-9]{32}", user_id)
                or not isinstance(user, dict)
                or not isinstance(user.get("username"), str)
                or not isinstance(user.get("name"), str)
            ):
                return None
            return user_id, user

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/progress":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            progress_path = (
                ACCOUNT_PROGRESS_DIR / f"{authenticated[0]}.json"
                if authenticated is not None
                else PROGRESS_PATH
            )
            try:
                with PROGRESS_LOCK:
                    saved = json.loads(progress_path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                saved = None
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
                self._send_json(500, {"error": f"Progress tidak dapat dibaca: {error}"})
                return
            self._send_json(200, saved)
            return
        if path == "/api/account":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(200, {"authenticated": False})
                return
            user_id, user = authenticated
            self._send_json(200, {
                "authenticated": True,
                "user": {
                    "id": user_id,
                    "name": user["name"],
                    "username": user["username"],
                    "photo": bool(user.get("photo")),
                },
            })
            return
        if path == "/api/account/photo":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
                return
            user_id, user = authenticated
            extension = user.get("photo")
            mime_types = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}
            if extension not in mime_types:
                self._send_json(404, {"error": "Foto profil belum tersedia."})
                return
            photo_path = PROFILE_PHOTO_DIR / f"{user_id}.{extension}"
            try:
                photo = photo_path.read_bytes()
            except OSError as error:
                self._send_json(500, {"error": f"Foto profil tidak dapat dibaca: {error}"})
                return
            self.send_response(200)
            self.send_header("Content-Type", mime_types[extension])
            self.send_header("Content-Length", str(len(photo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(photo)
            return
        if path == "/api/music":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
                return
            account_id = authenticated[0]
            try:
                with MUSIC_LOCK:
                    tracks = [
                        track for track in _read_music_library()
                        if track.get("account_id") == account_id
                    ]
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            self._send_json(200, {"tracks": [
                {"id": track["id"], "name": track["name"], "size": track["size"]}
                for track in tracks
            ]})
            return
        music_parts = path.split("/")
        if len(music_parts) == 4 and music_parts[:3] == ["", "api", "music"]:
            music_id = music_parts[3]
            if len(music_id) != 32 or any(character not in "0123456789abcdef" for character in music_id):
                self.send_error(404)
                return
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
                return
            account_id = authenticated[0]
            try:
                with MUSIC_LOCK:
                    track = next(
                        (
                            item for item in _read_music_library()
                            if item["id"] == music_id and item.get("account_id") == account_id
                        ),
                        None,
                    )
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if track is None:
                self.send_error(404)
                return
            audio_path = MUSIC_DIR / f"{music_id}{track['extension']}"
            try:
                audio_data = audio_path.read_bytes()
            except FileNotFoundError:
                self._send_json(404, {"error": "File musik tidak ditemukan."})
                return
            except OSError as error:
                self._send_json(500, {"error": f"File musik tidak dapat dibaca: {error}"})
                return
            status = 200
            response_data = audio_data
            content_range = None
            range_header = self.headers.get("Range")
            if range_header:
                try:
                    unit, value = range_header.split("=", 1)
                    if unit != "bytes" or "," in value:
                        raise ValueError
                    first, last = value.split("-", 1)
                    if first:
                        range_start = int(first)
                        range_end = int(last) if last else len(audio_data) - 1
                    else:
                        suffix_length = int(last)
                        if suffix_length <= 0:
                            raise ValueError
                        range_start = max(0, len(audio_data) - suffix_length)
                        range_end = len(audio_data) - 1
                    if range_start >= len(audio_data) or range_end < range_start:
                        raise ValueError
                    range_end = min(range_end, len(audio_data) - 1)
                    response_data = audio_data[range_start:range_end + 1]
                    content_range = f"bytes {range_start}-{range_end}/{len(audio_data)}"
                    status = 206
                except ValueError:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{len(audio_data)}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
            self.send_response(status)
            self.send_header("Content-Type", MUSIC_FORMATS[track["extension"]][0])
            self.send_header("Content-Length", str(len(response_data)))
            self.send_header("Accept-Ranges", "bytes")
            if content_range:
                self.send_header("Content-Range", content_range)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(response_data)
            return
        pages = {
            "/": WELCOME_PAGE,
            "/solar": PAGE,
            "/learn": LEARN_PAGE,
            "/lessons": ASTRONOMY_LESSONS_PAGE,
            "/game": COSMIC_QUEST_PAGE,
            "/galaxy-strike": GALAXY_STRIKE_PAGE,
            "/satellite": GAME_PAGE,
        }
        page = pages.get(path)
        if page is None:
            self.send_error(404)
            return

        page = page.replace("</body>", account_widget() + MUSIC_WIDGET + "\n</body>")
        content = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path in ("/api/auth/register", "/api/auth/login", "/api/auth/logout", "/api/account/profile", "/api/account/photo", "/api/music", "/api/progress") and not self._same_origin():
            self._send_json(403, {"error": "Permintaan lintas situs ditolak."})
            return
        if path == "/api/music":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
                return
            account_id = authenticated[0]
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(400, {"error": "Content-Length tidak valid."})
                return
            if content_length <= 0 or content_length > MAX_MUSIC_SIZE:
                self._send_json(413, {"error": "Ukuran file musik maksimal 20 MB."})
                return
            encoded_name = self.headers.get("X-Music-Filename", "")
            if not encoded_name or len(encoded_name) > 1000:
                self._send_json(400, {"error": "Nama file musik tidak valid."})
                return
            try:
                filename = unquote(encoded_name, errors="strict").replace("\\", "/")
            except UnicodeDecodeError:
                self._send_json(400, {"error": "Nama file musik tidak valid."})
                return
            filename = Path(filename).name.strip()
            extension = Path(filename).suffix.lower()
            if (
                not filename
                or len(filename) > 180
                or any(ord(character) < 32 or ord(character) == 127 for character in filename)
                or extension not in MUSIC_FORMATS
            ):
                self._send_json(400, {"error": "Gunakan file MP3, WAV, OGG, WebM, M4A, MP4, AAC, OPUS, atau FLAC."})
                return
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            expected_type = MUSIC_FORMATS[extension][0]
            if content_type not in (expected_type, "application/octet-stream"):
                self._send_json(415, {"error": "Jenis file musik tidak cocok dengan ekstensinya."})
                return
            audio_data = self.rfile.read(content_length)
            if len(audio_data) != content_length or not _valid_music_audio(extension, audio_data):
                self._send_json(400, {"error": "Isi file tidak cocok dengan format musik yang dipilih."})
                return
            music_id = secrets.token_hex(16)
            audio_path = MUSIC_DIR / f"{music_id}{extension}"
            temporary_path = MUSIC_DIR / f"{music_id}{extension}.tmp"
            try:
                with MUSIC_LOCK:
                    tracks = _read_music_library()
                    account_tracks = [
                        track for track in tracks
                        if track.get("account_id") == account_id
                    ]
                    if len(account_tracks) >= MAX_MUSIC_TRACKS:
                        self._send_json(409, {"error": "Perpustakaan musik penuh. Hapus lagu lama terlebih dahulu."})
                        return
                    MUSIC_DIR.mkdir(exist_ok=True)
                    temporary_path.write_bytes(audio_data)
                    temporary_path.replace(audio_path)
                    track = {
                        "id": music_id,
                        "name": filename,
                        "extension": extension,
                        "size": len(audio_data),
                        "account_id": account_id,
                    }
                    tracks.append(track)
                    _write_music_library(tracks)
            except (OSError, RuntimeError) as error:
                self._send_json(500, {"error": f"File musik tidak dapat disimpan: {error}"})
                return
            self._send_json(201, {"ok": True, "track": {"id": music_id, "name": filename}})
            return
        if path in ("/api/auth/register", "/api/auth/login"):
            body = self._read_json_body(8192)
            if body is None:
                return
            try:
                username = _normalize_username(body.get("username"))
                password = _validate_password(body.get("password"))
            except ValueError as error:
                self._send_json(400, {"error": str(error)})
                return
            if path == "/api/auth/register":
                name = body.get("name", username)
                if not isinstance(name, str):
                    self._send_json(400, {"error": "Nama tampilan tidak valid."})
                    return
                name = name.strip()
                if not 1 <= len(name) <= 32 or any(ord(character) < 32 for character in name):
                    self._send_json(400, {"error": "Nama tampilan harus berisi 1 sampai 32 karakter."})
                    return
                try:
                    name.encode("utf-8")
                except UnicodeEncodeError:
                    self._send_json(400, {"error": "Nama tampilan berisi karakter yang tidak valid."})
                    return
                user_id = secrets.token_hex(16)
                salt = secrets.token_bytes(16)
                user = {
                    "username": username,
                    "name": name,
                    "password_salt": salt.hex(),
                    "password_hash": _password_hash(password, salt).hex(),
                    "photo": None,
                }
                try:
                    with ACCOUNT_LOCK:
                        store = _read_account_store()
                        if any(
                            isinstance(existing, dict) and existing.get("username") == username
                            for existing in store["users"].values()
                        ):
                            self._send_json(409, {"error": "Nama pengguna sudah digunakan."})
                            return
                        store["users"][user_id] = user
                        cookie_header = _issue_session(store, user_id)
                        _write_account_store(store)
                except (OSError, RuntimeError) as error:
                    self._send_json(500, {"error": f"Akun tidak dapat disimpan: {error}"})
                    return
                self._send_json(201, {"ok": True}, {"Set-Cookie": cookie_header})
                return

            try:
                with ACCOUNT_LOCK:
                    store = _read_account_store()
                    match = next(
                        (
                            (user_id, user)
                            for user_id, user in store["users"].items()
                            if isinstance(user, dict) and user.get("username") == username
                        ),
                        None,
                    )
                    if match is None:
                        _password_hash(password, bytes(16))
                        self._send_json(401, {"error": "Nama pengguna atau kata sandi salah."})
                        return
                    user_id, user = match
                    try:
                        salt = bytes.fromhex(user["password_salt"])
                        expected_hash = bytes.fromhex(user["password_hash"])
                    except (KeyError, TypeError, ValueError):
                        self._send_json(401, {"error": "Nama pengguna atau kata sandi salah."})
                        return
                    if len(salt) != 16 or len(expected_hash) != 32 or not hmac.compare_digest(_password_hash(password, salt), expected_hash):
                        self._send_json(401, {"error": "Nama pengguna atau kata sandi salah."})
                        return
                    cookie_header = _issue_session(store, user_id)
                    _write_account_store(store)
            except (OSError, RuntimeError) as error:
                self._send_json(500, {"error": f"Akun tidak dapat dibaca atau sesi tidak dapat disimpan: {error}"})
                return
            self._send_json(200, {"ok": True}, {"Set-Cookie": cookie_header})
            return
        if path == "/api/auth/logout":
            cookie = SimpleCookie()
            try:
                cookie.load(self.headers.get("Cookie", ""))
            except CookieError as error:
                self._send_json(400, {"error": f"Cookie sesi tidak valid: {error}"})
                return
            session_cookie = cookie.get("cosmic_session")
            if session_cookie is not None and session_cookie.value:
                session_key = sha256(session_cookie.value.encode("utf-8")).hexdigest()
                try:
                    with ACCOUNT_LOCK:
                        store = _read_account_store()
                        store["sessions"].pop(session_key, None)
                        _write_account_store(store)
                except (OSError, RuntimeError) as error:
                    self._send_json(500, {"error": f"Tidak dapat mengakhiri sesi akun: {error}"})
                    return
            self._send_json(200, {"ok": True}, {
                "Set-Cookie": "cosmic_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
            })
            return
        if path == "/api/account/profile":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
                return
            body = self._read_json_body(4096)
            if body is None:
                return
            name = body.get("name")
            if not isinstance(name, str):
                self._send_json(400, {"error": "Nama tampilan tidak valid."})
                return
            name = name.strip()
            if not 1 <= len(name) <= 32 or any(ord(character) < 32 for character in name):
                self._send_json(400, {"error": "Nama tampilan harus berisi 1 sampai 32 karakter."})
                return
            try:
                name.encode("utf-8")
            except UnicodeEncodeError:
                self._send_json(400, {"error": "Nama tampilan berisi karakter yang tidak valid."})
                return
            user_id, _ = authenticated
            try:
                with ACCOUNT_LOCK:
                    store = _read_account_store()
                    user = store["users"].get(user_id)
                    if not isinstance(user, dict):
                        self._send_json(401, {"error": "Akun tidak ditemukan. Silakan masuk kembali."})
                        return
                    user["name"] = name
                    _write_account_store(store)
            except (OSError, RuntimeError) as error:
                self._send_json(500, {"error": f"Nama akun tidak dapat disimpan: {error}"})
                return
            self._send_json(200, {"ok": True})
            return
        if path == "/api/account/photo":
            try:
                authenticated = self._authenticated_user()
            except RuntimeError as error:
                self._send_json(500, {"error": str(error)})
                return
            if authenticated is None:
                self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
                return
            body = self._read_json_body(3 * 1024 * 1024)
            if body is None:
                return
            data_url = body.get("dataUrl")
            if not isinstance(data_url, str) or len(data_url) > 2_900_000:
                self._send_json(400, {"error": "Format atau ukuran foto tidak valid."})
                return
            image_formats = {
                "data:image/png;base64,": ("png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
                "data:image/jpeg;base64,": ("jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
                "data:image/webp;base64,": ("webp", lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"),
            }
            match = next(((prefix, info) for prefix, info in image_formats.items() if data_url.startswith(prefix)), None)
            if match is None:
                self._send_json(400, {"error": "Gunakan foto PNG, JPG, atau WebP."})
                return
            prefix, (extension, validate_image) = match
            try:
                photo = b64decode(data_url[len(prefix):], validate=True)
            except (Base64Error, ValueError):
                self._send_json(400, {"error": "Data foto tidak valid."})
                return
            if not photo or len(photo) > 2 * 1024 * 1024 or not validate_image(photo):
                self._send_json(400, {"error": "Foto rusak atau ukurannya melebihi 2 MB."})
                return
            user_id, user = authenticated
            photo_path = PROFILE_PHOTO_DIR / f"{user_id}.{extension}"
            temporary_path = PROFILE_PHOTO_DIR / f"{user_id}.{extension}.tmp"
            try:
                PROFILE_PHOTO_DIR.mkdir(exist_ok=True)
                temporary_path.write_bytes(photo)
                temporary_path.replace(photo_path)
                with ACCOUNT_LOCK:
                    store = _read_account_store()
                    stored_user = store["users"].get(user_id)
                    if not isinstance(stored_user, dict):
                        raise RuntimeError("Akun tidak ditemukan.")
                    old_extension = stored_user.get("photo")
                    stored_user["photo"] = extension
                    _write_account_store(store)
                if old_extension in ("png", "jpg", "webp") and old_extension != extension:
                    old_path = PROFILE_PHOTO_DIR / f"{user_id}.{old_extension}"
                    try:
                        old_path.unlink()
                    except FileNotFoundError:
                        pass
            except (OSError, RuntimeError) as error:
                self._send_json(500, {"error": f"Foto profil tidak dapat disimpan: {error}"})
                return
            self._send_json(200, {"ok": True})
            return
        if path != "/api/progress":
            self.send_error(404)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Content-Length tidak valid."})
            return
        if content_length <= 0 or content_length > 65536:
            self._send_json(413, {"error": "Ukuran progress tidak valid."})
            return

        try:
            progress = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            self._send_json(400, {"error": f"JSON progress tidak valid: {error}"})
            return

        if not isinstance(progress, dict):
            self._send_json(400, {"error": "Progress harus berupa objek JSON."})
            return
        for field in ("xp", "coins", "stars"):
            if type(progress.get(field)) is not int or progress[field] < 0:
                self._send_json(400, {"error": f"Nilai {field} tidak valid."})
                return
        daily_streak = progress.get("dailyStreak", 0)
        last_daily_date = progress.get("lastDailyDate", "")
        lives = progress.get("lives", 5)
        lives_date = progress.get("livesDate", "")
        progress_version = progress.get("progressVersion", 1)
        completed = progress.get("completed")
        question_rewards = progress.get("questionRewards", [])
        discoveries = progress.get("discoveries")
        achievements = progress.get("achievements")
        if (
            not isinstance(completed, list)
            or any(type(level) is not int or not 1 <= level <= MAX_GAME_LEVELS for level in completed)
            or not isinstance(question_rewards, list)
            or len(question_rewards) > MAX_GAME_LEVELS * QUESTIONS_PER_LEVEL
            or any(not _is_valid_question_reward(item) for item in question_rewards)
            or not isinstance(discoveries, list)
            or any(not isinstance(item, str) or len(item) > 80 for item in discoveries)
            or not isinstance(achievements, list)
            or any(not isinstance(item, str) or len(item) > 80 for item in achievements)
            or type(progress_version) is not int
            or progress_version not in (1, 2)
            or not isinstance(progress.get("dailyDate", ""), str)
            or not isinstance(progress.get("dailyDone", False), bool)
            or type(daily_streak) is not int
            or not 0 <= daily_streak <= 36500
            or not isinstance(last_daily_date, str)
            or len(last_daily_date) > 10
            or type(lives) is not int
            or not 0 <= lives <= 5
            or not isinstance(lives_date, str)
            or len(lives_date) > 10
        ):
            self._send_json(400, {"error": "Daftar progress atau tantangan harian tidak valid."})
            return

        saved = {
            "progressVersion": progress_version,
            "xp": progress["xp"],
            "coins": progress["coins"],
            "stars": progress["stars"],
            "lives": lives,
            "livesDate": lives_date,
            "completed": sorted(set(completed)),
            "questionRewards": list(dict.fromkeys(question_rewards)),
            "discoveries": list(dict.fromkeys(discoveries)),
            "achievements": list(dict.fromkeys(achievements)),
            "dailyDate": progress.get("dailyDate", ""),
            "dailyDone": progress.get("dailyDone", False),
            "dailyStreak": daily_streak,
            "lastDailyDate": last_daily_date,
        }
        try:
            authenticated = self._authenticated_user()
        except RuntimeError as error:
            self._send_json(500, {"error": str(error)})
            return
        account_id = authenticated[0] if authenticated is not None else None
        if progress.get("accountId") != account_id:
            self._send_json(409, {"error": "Akun berubah. Muat ulang halaman sebelum menyimpan progress."})
            return
        progress_path = (
            ACCOUNT_PROGRESS_DIR / f"{account_id}.json"
            if account_id is not None
            else PROGRESS_PATH
        )
        temporary_path = progress_path.with_suffix(".tmp")
        try:
            with PROGRESS_LOCK:
                if account_id is not None:
                    ACCOUNT_PROGRESS_DIR.mkdir(exist_ok=True)
                temporary_path.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
                temporary_path.replace(progress_path)
        except OSError as error:
            self._send_json(500, {"error": f"Progress tidak dapat disimpan: {error}"})
            return
        self._send_json(200, {"ok": True})

    def do_DELETE(self):
        path = urlsplit(self.path).path
        prefix = "/api/music/"
        if not path.startswith(prefix):
            self.send_error(404)
            return
        if not self._same_origin():
            self._send_json(403, {"error": "Permintaan lintas situs ditolak."})
            return
        music_id = path[len(prefix):]
        if len(music_id) != 32 or any(character not in "0123456789abcdef" for character in music_id):
            self.send_error(404)
            return
        try:
            authenticated = self._authenticated_user()
        except RuntimeError as error:
            self._send_json(500, {"error": str(error)})
            return
        if authenticated is None:
            self._send_json(401, {"error": "Masuk ke akun terlebih dahulu."})
            return
        account_id = authenticated[0]
        try:
            with MUSIC_LOCK:
                tracks = _read_music_library()
                track = next(
                    (
                        item for item in tracks
                        if item["id"] == music_id and item.get("account_id") == account_id
                    ),
                    None,
                )
                if track is None:
                    self.send_error(404)
                    return
                _write_music_library([item for item in tracks if item["id"] != music_id])
                audio_path = MUSIC_DIR / f"{music_id}{track['extension']}"
                try:
                    audio_path.unlink()
                except FileNotFoundError:
                    pass
        except (OSError, RuntimeError) as error:
            self._send_json(500, {"error": f"File musik tidak dapat dihapus: {error}"})
            return
        self._send_json(200, {"ok": True})


class SingleInstanceHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False


def main():
    try:
        server = SingleInstanceHTTPServer(("127.0.0.1", APP_PORT), VisualizerHandler)
    except OSError as error:
        if error.errno == EADDRINUSE:
            raise SystemExit(
                f"Port {APP_PORT} sedang digunakan. Tutup instance Astronomy yang lain, "
                "atau atur ASTRONOMY_PORT ke port yang kosong."
            ) from error
        raise
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Solar System Orbit Visualizer berjalan di {url}")
        print("Akun lokal menggunakan nama pengguna dan kata sandi.")
        print("Tekan Ctrl+C untuk berhenti.")
        if not webbrowser.open(url):
            print("Browser tidak terbuka otomatis. Buka URL di atas secara manual.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nVisualizer dihentikan.")


if __name__ == "__main__":
    main()
