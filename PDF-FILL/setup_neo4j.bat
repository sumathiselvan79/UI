@echo off
echo ========================================
echo Starting Neo4j Database with Docker
echo ========================================
echo.

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not running!
    echo Please start Docker Desktop and try again.
    pause
    exit /b 1
)

echo Docker is running...
echo.

REM Start Neo4j container
echo Starting Neo4j container...
docker-compose up -d

if errorlevel 1 (
    echo ERROR: Failed to start Neo4j container!
    pause
    exit /b 1
)

echo.
echo ========================================
echo Neo4j Started Successfully!
echo ========================================
echo.
echo Neo4j Browser: http://localhost:7474
echo Bolt Connection: bolt://localhost:7687
echo.
echo Default Credentials:
echo   Username: neo4j
echo   Password: password123
echo.
echo Waiting for Neo4j to be ready...
timeout /t 10 /nobreak >nul

echo.
echo Checking Neo4j status...
docker ps | findstr cidc-neo4j

echo.
echo Setup complete! You can now access Neo4j Browser at http://localhost:7474
pause
