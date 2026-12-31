import React, { useRef, useEffect } from 'react';
import PropTypes from 'prop-types';
import urlParse from 'url-parse';

import videojs from 'video.js';
import 'videojs-contrib-ads';
import 'videojs-contrib-quality-levels';
import 'videojs-http-source-selector';
import 'videojs-ima';

import './VideoPlayer.scss';

export function formatInnerLink(url, baseUrl) {
  let link = urlParse(url, {});
  if ('' === link.origin || 'null' === link.origin || !link.origin) {
    link = urlParse(baseUrl + '/' + url.replace(/^\//g, ''), {});
  }
  return link.toString();
}

export function VideoPlayerError(props) {
  return (
    <div className="error-container">
      <div className="error-container-inner">
        <span className="icon-wrap">
          <i className="material-icons">error_outline</i>
        </span>
        <span className="msg-wrap">{props.errorMessage}</span>
      </div>
    </div>
  );
}

VideoPlayerError.propTypes = {
  errorMessage: PropTypes.string.isRequired,
};

function inferVideoSourceType(url) {
  const normalizedUrl = (url ?? '').toString().split('?')[0].toLowerCase();

  if (normalizedUrl.endsWith('.m3u8')) {
    return 'application/x-mpegURL';
  }

  if (normalizedUrl.endsWith('.mp4')) {
    return 'video/mp4';
  }

  if (normalizedUrl.endsWith('.webm')) {
    return 'video/webm';
  }

  return 'application/x-mpegURL';
}

export function VideoPlayerEmbed(props) {
  console.log("props player embed", props);
  // La vista previa convive con el reproductor principal: necesita su propio id.
  const playerId = props.isPreview ? 'content_video_preview' : 'content_video';
  const videoElemRef = useRef(null);
  const playerRef = useRef(null);

  useEffect(() => {
    const balancerDebug = props.playback_url_token?._balancer;
    if (balancerDebug) {
      console.log('[CDN balancer]', balancerDebug);
    }
  }, [props.playback_url_token]);

  const streamBlocked =
    !!props.is_stream && !!props.stream_requires_payment && !props.stream_entitled;

  const playerStates = {
    playerVolume: props.playerVolume ?? 1,
    playerSoundMuted: props.playerSoundMuted ?? false,
    videoQuality: props.videoQuality ?? 'Auto',
    videoPlaybackSpeed: props.videoPlaybackSpeed ?? 1,
    inTheaterMode: props.inTheaterMode ?? false,
  };

  const onClickNext = () => {
    props.onClickNextCallback?.();
  };

  const onClickPrevious = () => {
    props.onClickPreviousCallback?.();
  };

  const onPlayerStateUpdate = (newState) => {
    props.onStateUpdateCallback?.(newState);
  };

  const initPlayer = () => {
    if (streamBlocked) return;
    if (playerRef.current || props.errorMessage || !videoElemRef.current) return;

    if (!props.inEmbed) {
      window.removeEventListener('focus', initPlayer);
      document.removeEventListener('visibilitychange', initPlayer);
      videoElemRef.current.focus();
    }

    const subtitles = {
      on: false,
      languages: [],
    };

    if (props.subtitlesInfo?.length) {
      props.subtitlesInfo.forEach((sub) => {
        if (sub.src && sub.srclang && sub.label) {
          subtitles.languages.push({
            src: formatInnerLink(sub.src, props.siteUrl),
            srclang: sub.srclang,
            label: sub.label,
          });
        }
      });
      subtitles.on = subtitles.languages.length > 0;
    }

    console.log("props",props);

    let sources;
    const mediaIdSource = props.url.split('m=')[1];

    if (props.stream !== '') {
      const extractStreamKey = (url) => {
        try {
          const parsed = new URL(url);
          const pathParts = parsed.pathname.split('/').filter(Boolean);
          return pathParts[0] || null;
        } catch {
          return null;
        }
      };
    
      const streamKey = extractStreamKey(props.stream);
      const tokenEntry = props.playback_url_token?.[streamKey];
      const finalUrl = tokenEntry?.url
        ? tokenEntry.url
        : tokenEntry?.token
          ? `${props.stream}?${tokenEntry.token}`
          : props.stream;
    
      console.log("🎯 Stream key detectado:", streamKey);
      console.log("🔐 Token aplicado:", tokenEntry?.token);
      console.log("▶️ Final HLS URL:", finalUrl);
    
      sources = [
        {
          src: finalUrl,
          type: inferVideoSourceType(finalUrl)
        }
      ];
    } else {
      const vodFromServer = props.playback_url_token?.vod?.url;
      sources = vodFromServer
        ? [
            {
              src: vodFromServer,
              type: inferVideoSourceType(vodFromServer)
            }
          ]
        : []
    }

    const player = videojs(videoElemRef.current, {
      enabledTouchControls: true,
      controls: true,
      autoplay: !props.isPreview,
      muted : false,
      liveui: false,
      poster: props.poster,
      sources: sources,
      bigPlayButton: true,
      volume: playerStates.playerVolume,
      soundMuted: playerStates.playerSoundMuted,
      theaterMode: playerStates.inTheaterMode,
      videoPreviewThumb: props.previewSprite,
      controlBar: {
        theaterMode: props.hasTheaterMode,
        pictureInPictureToggle: false,
        next: props.hasNextLink,
        previous: props.hasPreviousLink,
        enableLowInitialPlaylist: false
      }
    });

    playerRef.current = player;
    props.onPlayerInitCallback?.(player);

    player.qualityLevels();
    player.httpSourceSelector({
      default: 'auto'
    });

    if(props.hls_file !== ''){
      player.volume(0);
      player.muted(true);
    }

    if (subtitles.on) {
      subtitles.languages.forEach((track) => {
        player.addRemoteTextTrack(
          {
            kind: 'subtitles',
            src: track.src,
            srclang: track.srclang,
            label: track.label,
            default: false,
          },
          false
        );
      });
    }
    console.log("props video embed",props.adsTag);

    if (props.adsTag?.url && window.google?.ima) {
      try {
        player.ima({
          id: `${playerId}_html5_api`,
          adTagUrl: props.adsTag.url,
        });
      } catch (e) {
        console.warn('No se pudieron cargar los anuncios', e);
      }
    }
    player.ready(function () {

      player.on('loadedmetadata', () => {
        videoDuration = player.duration();
      });

      let videoDuration = 0;
      let progressTracked = {
          25: false,
          50: false,
          75: false
      };
      videoDuration = player.duration();

      player.on('play', () => {
        if (props.isPreview) {
          document.querySelectorAll('video').forEach((video) => {
            if (!player.el().contains(video)) video.pause();
          });
        }
        if (window._paq) {
          console.log("play");
          window._paq.push([
            'trackEvent',
            'Video',
            'Play',
            props.title || 'Video sin título',
          ]);
        }
      });

      player.on('ended', () => {
        console.log("ended");
        if (window._paq) {
          window._paq.push([
            'trackEvent',
            'Video',
            'Ended',
            props.title || 'Video sin título',
          ]);
        }
      });

    player.on('timeupdate', () => {
      const currentTime = player.currentTime();
      const percent = (currentTime / videoDuration) * 100;
      const rounded = Math.floor(percent);

      if (rounded >= 25 && !progressTracked[25]) {
          window._paq.push(['trackEvent', 'Video', '25%', props.title ]);
          progressTracked[25] = true;
      }

      if (rounded >= 50 && !progressTracked[50]) {
          window._paq.push(['trackEvent', 'Video', '50%', props.title ]);
          progressTracked[50] = true;
      }

      if (rounded >= 75 && !progressTracked[75]) {
          window._paq.push(['trackEvent', 'Video', '75%', props.title ]);
          progressTracked[75] = true;
      }
    });

  });

  };
  

  const unsetPlayer = () => {
    if (playerRef.current) {
      playerRef.current.dispose();
      playerRef.current = null;
    }
  };

  useEffect(() => {
    if (streamBlocked) {
      unsetPlayer();
      return;
    }
    // El SDK de anuncios es opcional: si un bloqueador o la red lo impide, el video arranca igual.
    let started = false;
    const start = () => {
      if (started) return;
      started = true;
      initPlayer();
    };
    let adsTimeout = null;

    if (props.adsTag?.url && !window.google?.ima) {
      const script = document.createElement('script');
      script.src = 'https://imasdk.googleapis.com/js/sdkloader/ima3.js';
      script.async = true;
      script.onload = start;
      script.onerror = start;
      document.body.appendChild(script);
      adsTimeout = setTimeout(start, 4000);
    } else {
      start();
    }

    return () => {
      started = true;
      clearTimeout(adsTimeout);
      unsetPlayer();
    };
  }, [streamBlocked]);

  if (streamBlocked) {
    return (
      <div className="video-player video-player-paywall">
        <div className="video-player-paywall-inner">
          <div className="video-player-paywall-title">Acceso restringido</div>
          <div className="video-player-paywall-subtitle">
            Debes comprar acceso para reproducir este stream.
          </div>
          {props.stream_checkout_url ? (
            <a
              className="video-player-paywall-button"
              href={props.stream_checkout_url}
              target="_top"
              rel="noreferrer"
            >
              Comprar acceso
            </a>
          ) : null}
        </div>
      </div>
    );
  }

  return props.errorMessage === null ? (
    <div className="video-player">
      <video
        ref={videoElemRef}
        id={playerId}
        className="video-js vjs-mediacms native-dimensions"
      ></video>
    </div>
  ) : (
    <VideoPlayerError errorMessage={props.errorMessage} />
  );
}

VideoPlayerEmbed.propTypes = {
  playerVolume: PropTypes.string,
  playerSoundMuted: PropTypes.bool,
  videoQuality: PropTypes.string,
  videoPlaybackSpeed: PropTypes.number,
  inTheaterMode: PropTypes.bool,
  siteId: PropTypes.string.isRequired,
  siteUrl: PropTypes.string.isRequired,
  errorMessage: PropTypes.string,
  cornerLayers: PropTypes.object,
  inEmbed: PropTypes.bool.isRequired,
  isPreview: PropTypes.bool,
  sources: PropTypes.array.isRequired,
  info: PropTypes.object.isRequired,
  enableAutoplay: PropTypes.bool.isRequired,
  hasTheaterMode: PropTypes.bool.isRequired,
  poster: PropTypes.string,
  adsTag : PropTypes.object,
  hls_file : PropTypes.string,
  previewSprite: PropTypes.object,
  onClickPreviousCallback: PropTypes.func,
  onClickNextCallback: PropTypes.func,
  onPlayerInitCallback: PropTypes.func,
  onStateUpdateCallback: PropTypes.func,
  onUnmountCallback: PropTypes.func,
  is_stream: PropTypes.bool,
  stream_requires_payment: PropTypes.bool,
  stream_entitled: PropTypes.bool,
  stream_checkout_url: PropTypes.string,
};

VideoPlayerEmbed.defaultProps = {
  errorMessage: null,
  cornerLayers: {},
};
