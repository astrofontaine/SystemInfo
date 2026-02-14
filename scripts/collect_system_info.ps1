param(
    [Parameter(Mandatory = $false)]
    [string]$Sections = "CPU,RAM,DISK,OS"
)

$selectedSections = $Sections.Split(',') |
    ForEach-Object { $_.Trim().ToUpperInvariant() } |
    Where-Object { $_ -ne "" }

$result = [ordered]@{
    Hostname = $env:COMPUTERNAME
    CollectedAt = (Get-Date).ToString("o")
}

if ($selectedSections -contains "CPU") {
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed
    $result.CPU = [ordered]@{
        Name = $cpu.Name
        Cores = $cpu.NumberOfCores
        LogicalProcessors = $cpu.NumberOfLogicalProcessors
        MaxClockMHz = $cpu.MaxClockSpeed
    }
}

if ($selectedSections -contains "RAM") {
    $comp = Get-CimInstance Win32_ComputerSystem
    $modules = Get-CimInstance Win32_PhysicalMemory

    $result.RAM = [ordered]@{
        TotalGB = [math]::Round($comp.TotalPhysicalMemory / 1GB, 2)
        Modules = @(
            $modules | ForEach-Object {
                [ordered]@{
                    BankLabel = $_.BankLabel
                    CapacityGB = [math]::Round($_.Capacity / 1GB, 2)
                    SpeedMHz = $_.Speed
                    Manufacturer = $_.Manufacturer
                }
            }
        )
    }
}

if ($selectedSections -contains "DISK") {
    $drives = Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3"

    $result.Disk = @(
        $drives | ForEach-Object {
            [ordered]@{
                Drive = $_.DeviceID
                FileSystem = $_.FileSystem
                SizeGB = [math]::Round($_.Size / 1GB, 2)
                FreeGB = [math]::Round($_.FreeSpace / 1GB, 2)
            }
        }
    )
}

if ($selectedSections -contains "OS") {
    $os = Get-CimInstance Win32_OperatingSystem

    $result.OS = [ordered]@{
        Caption = $os.Caption
        Version = $os.Version
        BuildNumber = $os.BuildNumber
        LastBootUpTime = $os.LastBootUpTime
    }
}

if ($selectedSections -contains "GPU") {
    $gpus = Get-CimInstance Win32_VideoController

    $result.GPU = @(
        $gpus | ForEach-Object {
            [ordered]@{
                Name = $_.Name
                DriverVersion = $_.DriverVersion
                AdapterRAMGB = if ($_.AdapterRAM) { [math]::Round($_.AdapterRAM / 1GB, 2) } else { $null }
            }
        }
    )
}

$result | ConvertTo-Json -Depth 6
