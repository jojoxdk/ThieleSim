"""Listening filters for the 48 kHz take rate."""
import numpy as np

HALF=64
t=np.arange(-HALF,HALF+1)
kernel=np.sinc(t*(2*2800/48000))*np.kaiser(len(t),8.6)
kernel=(kernel/kernel.sum()).astype('f')

def clean_audio(samples):
 x=np.asarray(samples,dtype='f')
 if x.ndim!=1:raise ValueError('Filter one channel at a time')
 if not len(x):return x.copy()
 # A centered offline FIR keeps the video and microphone timing unchanged.
 return np.convolve(np.pad(x,HALF,mode='edge'),kernel,mode='valid')

def highpass_audio(samples):
 # Subtract a one-pole 10 Hz low-pass. Short blocks keep exponential
 # weights well conditioned and carry the filter state across the take.
 x=np.asarray(samples)
 out=np.empty_like(x,dtype='f')
 pole=np.exp(-2*np.pi*10/48000)
 decay=pole**np.arange(1,2049)
 weight=(1-pole)/decay
 last=0.
 for start in range(0,len(x),len(decay)):
  block=x[start:start+len(decay)]
  low=decay[:len(block)]*(last+np.cumsum(block*weight[:len(block)]))
  out[start:start+len(block)]=block-low
  last=low[-1]
 return out
