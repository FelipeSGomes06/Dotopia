# Dotopia TTS: fixed script. The text to speak arrives as UTF-8 on stdin and is spoken literally.
# -Check only reports the first installed, enabled pt-BR voice (exit 3 if none).
param([switch]$Check)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice = $synth.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'pt-BR' } | Select-Object -First 1
    if (-not $voice) { [Console]::Error.WriteLine('NO_PT_BR_VOICE'); exit 3 }
    if ($Check) { [Console]::Out.WriteLine($voice.VoiceInfo.Name); exit 0 }
    $reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
    $text = $reader.ReadToEnd()
    if ([string]::IsNullOrWhiteSpace($text)) { exit 0 }
    $synth.SelectVoice($voice.VoiceInfo.Name)
    $synth.SetOutputToDefaultAudioDevice()
    # Speak(string) treats the input as plain text, never SSML.
    $synth.Speak($text)
} finally {
    $synth.Dispose()
}
