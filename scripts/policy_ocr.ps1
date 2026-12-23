# Read one base64 PNG per line from the local PDF worker. Return UTF-8 JSON lines.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
} | Select-Object -First 1

function Receive-OperationResult($operation, [Type]$kind) {
    $task = $method.MakeGenericMethod($kind).Invoke($null, @($operation))
    $task.GetAwaiter().GetResult()
}

$language = [Windows.Globalization.Language]::new('en-US')
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language)
if ($null -eq $engine -or $engine.RecognizerLanguage.LanguageTag -cne 'en-US') { throw 'Missing en-US OCR' }
while ($null -ne ($inputLine = [Console]::ReadLine())) {
    $buffer = [System.IO.MemoryStream]::new([Convert]::FromBase64String($inputLine))
    $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($buffer)
    $bitmap = $null
    try {
        $decoder = Receive-OperationResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Receive-OperationResult ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $result = Receive-OperationResult ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $lines = @($result.Lines | ForEach-Object { $_.Text })
        [Console]::WriteLine((ConvertTo-Json -Compress -InputObject $lines))
    } finally {
        if ($null -ne $bitmap) { $bitmap.Dispose() }
        $stream.Dispose()
        $buffer.Dispose()
    }
}
