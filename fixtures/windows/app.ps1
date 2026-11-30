param([string]$ReadyFile = "fixture-ready")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$state = @{ note = ""; applied = 0; remember = $false }
$stateFile = Join-Path (Get-Location) "fixture-state.json"

$form = New-Object System.Windows.Forms.Form
$form.Text = "Lab Fixture"
$form.ClientSize = New-Object System.Drawing.Size(520, 300)
$form.StartPosition = "CenterScreen"
$form.BackColor = [System.Drawing.Color]::FromArgb(25, 43, 66)

function New-Label($text, $top) {
    $label = New-Object System.Windows.Forms.Label
    $label.Text = $text
    $label.ForeColor = [System.Drawing.Color]::White
    $label.Font = New-Object System.Drawing.Font("Segoe UI", 14)
    $label.AutoSize = $true
    $label.Location = New-Object System.Drawing.Point(24, $top)
    return $label
}

$form.Controls.Add((New-Label "Note" 20))

$note = New-Object System.Windows.Forms.TextBox
$note.Name = "Note"
$note.AccessibleName = "Note"
$note.Font = New-Object System.Drawing.Font("Segoe UI", 14)
$note.Location = New-Object System.Drawing.Point(24, 48)
$note.Size = New-Object System.Drawing.Size(460, 30)
$form.Controls.Add($note)

$remember = New-Object System.Windows.Forms.CheckBox
$remember.Name = "Remember"
$remember.AccessibleName = "Remember"
$remember.Text = "Remember state"
$remember.ForeColor = [System.Drawing.Color]::White
$remember.Location = New-Object System.Drawing.Point(24, 90)
$remember.AutoSize = $true
$form.Controls.Add($remember)

$apply = New-Object System.Windows.Forms.Button
$apply.Name = "Apply"
$apply.AccessibleName = "Apply"
$apply.Text = "Apply"
$apply.Location = New-Object System.Drawing.Point(24, 124)
$apply.Size = New-Object System.Drawing.Size(120, 36)
$form.Controls.Add($apply)

$reset = New-Object System.Windows.Forms.Button
$reset.Name = "Reset"
$reset.AccessibleName = "Reset"
$reset.Text = "Reset"
$reset.Location = New-Object System.Drawing.Point(156, 124)
$reset.Size = New-Object System.Drawing.Size(120, 36)
$form.Controls.Add($reset)

$form.Controls.Add((New-Label "Status" 180))
$status = New-Object System.Windows.Forms.TextBox
$status.Name = "Status"
$status.AccessibleName = "Status"
$status.ReadOnly = $true
$status.Text = "BEFORE"
$status.Font = New-Object System.Drawing.Font("Segoe UI", 14)
$status.Location = New-Object System.Drawing.Point(24, 208)
$status.Size = New-Object System.Drawing.Size(460, 30)
$form.Controls.Add($status)

$apply.Add_Click({
    $state.note = $note.Text
    $state.applied = $state.applied + 1
    $state.remember = $remember.Checked
    $shown = $state.note
    if (-not $shown) { $shown = "no note" }
    $status.Text = "AFTER: " + $shown
    if ($state.remember) { ($state | ConvertTo-Json) | Set-Content -Path $stateFile -Encoding UTF8 }
})

$reset.Add_Click({
    $state = @{ note = ""; applied = 0; remember = $false }
    $note.Text = ""
    $remember.Checked = $false
    $status.Text = "BEFORE"
    if (Test-Path $stateFile) { Remove-Item $stateFile }
})

$form.Add_Shown({
    $form.Activate()
    $note.Focus() | Out-Null
    New-Item -ItemType File -Force -Path (Join-Path (Get-Location) $ReadyFile) | Out-Null
})

[void]$form.ShowDialog()
