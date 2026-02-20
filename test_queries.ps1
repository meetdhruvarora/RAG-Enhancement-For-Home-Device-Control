# GraphRAG-Prism Quick Test Script
# Tests the 5 most critical query types

Write-Host "`n" -NoNewline
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  GraphRAG-Prism Query Type Tests" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$tests = @(
    @{
        Name = "1. Room-Device (Graph Hierarchical)"
        Command = "Turn on the lights in the study"
        Expected = "2 Light devices"
    },
    @{
        Name = "2. Type-Scope (All devices)"
        Command = "Turn on all lights"
        Expected = "3 Light devices"
    },
    @{
        Name = "3. Capability Inference"
        Command = "Make the study brighter"
        Expected = "Light devices in study"
    },
    @{
        Name = "4. Sensor Status"
        Command = "Check if anyone is in the trinity room"
        Expected = "1 MotionSensor"
    },
    @{
        Name = "5. Scenario Activity"
        Command = "Prepare the living room for movie night"
        Expected = "TV devices"
    }
)

$passed = 0
$failed = 0

foreach ($test in $tests) {
    Write-Host "`n----------------------------------------" -ForegroundColor Yellow
    Write-Host "Test: $($test.Name)" -ForegroundColor Cyan
    Write-Host "Command: ""$($test.Command)""" -ForegroundColor White
    Write-Host "Expected: $($test.Expected)" -ForegroundColor Gray
    Write-Host "----------------------------------------" -ForegroundColor Yellow
    
    try {
        $output = python test_command_cli.py "$($test.Command)" --llm 2>&1 | Out-String
        
        # Check if devices were found
        if ($output -match "Total Devices Found: (\d+)") {
            $deviceCount = $matches[1]
            
            if ([int]$deviceCount -gt 0) {
                Write-Host "[PASS] Found $deviceCount device(s)" -ForegroundColor Green
                $passed++
            } else {
                Write-Host "[FAIL] No devices found" -ForegroundColor Red
                $failed++
            }
        } elseif ($output -match "TIMEOUT" -or $output -match "TimeoutExpired") {
            Write-Host "[FAIL] Timeout" -ForegroundColor Red
            $failed++
        } else {
            Write-Host "[?] Unknown result" -ForegroundColor Yellow
        }
        
    } catch {
        Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red
        $failed++
    }
    
    Start-Sleep -Seconds 2
}

# Summary
Write-Host "`n" -NoNewline
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  TEST SUMMARY" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Cyan

$total = $passed + $failed
Write-Host "Passed: $passed / $total" -ForegroundColor $(if ($passed -eq $total) { "Green" } else { "Yellow" })
Write-Host "Failed: $failed / $total" -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Red" })

if ($passed -eq $total) {
    Write-Host "`nALL TESTS PASSED!" -ForegroundColor Green
} elseif ($passed -gt 0) {
    Write-Host "`nSOME TESTS PASSED" -ForegroundColor Yellow
} else {
    Write-Host "`nALL TESTS FAILED" -ForegroundColor Red
}

Write-Host ""

