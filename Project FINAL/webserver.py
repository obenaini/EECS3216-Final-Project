from flask import Flask, jsonify
import threading
import serial
import time

from collections import deque
from datetime import datetime

#Store up to 100 data points for our plotly graph, this value could be adjusted based on our desired timeframe
temp_history = deque(maxlen=100)
humid_history = deque(maxlen=100)

app = Flask(__name__)

#Common shared variables, with display_fahrenheit being updated by our switch on the DE-10
temperature = None
humidity = None
display_fahrenheit = False

#Serial reader thread (runs in background)
def read_serial():
    global temperature, humidity, display_fahrenheit, temp_history, humid_history
    with serial.Serial('COM3', 115200, timeout=1) as ser:
        while True:
            try:
                line = ser.readline().decode('utf-8').strip()
                if line.startswith("Received raw:"):
                    continue  #Ignore UART control message
                elif "Mode switched to Fahrenheit" in line:
                    if not display_fahrenheit:
                        temp_history.clear()  #Reset temperature history ONLY, we dont want humidity graph to reset when switching
                        display_fahrenheit = True
                elif "Mode switched to Celsius" in line:
                    if display_fahrenheit:
                        temp_history.clear()  #same thing as above
                        display_fahrenheit = False
                elif "Temperature:" in line and "Humidity:" in line:
                    parts = line.split('|')
                    temp_part = parts[0].split(':')[1].strip().replace("°F", "").replace("°C", "")
                    hum_part = parts[1].split(':')[1].strip().replace("%", "")
                    temperature = float(temp_part)
                    humidity = float(hum_part)
                    timestamp = datetime.now().strftime('%H:%M:%S')
                    temp_history.append((timestamp, temperature))
                    humid_history.append((timestamp, humidity))
            except Exception as e:
                print("Serial read error:", e)
            time.sleep(0.1)

#Start serial thread
threading.Thread(target=read_serial, daemon=True).start()

#HTML set up: This is our actual website set up, organizing our UI elements and initializing everything we need to have plotly create our
#Dynamically updating graphs for temperature and humidity.
@app.route('/')
def home():
    return '''
    <html>
      <head>
        <title>Sensor Dashboard</title>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
          body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
          }
          .container {
            display: flex;
            flex-direction: row;
            height: 100vh;
          }
          .left-panel {
            width: 20%;
            background-color: #f2f2f2;
            padding: 30px;
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
            align-items: center;
          }
          
          .left-panel h1 {
            margin-bottom: 20px;
          }

          /* Circle for temperature and humidity */
          .circle {
            width: 200px;
            height: 200px;
            background-color: #e6e6e6;
            border: 5px solid #ccc;
            border-radius: 50%;
            display: flex;
            justify-content: center;
            align-items: center;
            margin-bottom: 20px;
            font-size: 2em;
            font-weight: bold;
            color: #333;
          }
          /* We seperate the two circles so that we can control border color and data entered*/
          .temp-circle {
            margin-bottom: 20px;
            border-color: red;
          }
          .humid-circle {
            margin-top: 20px;
            border-color: blue;
          }
          /* Control buttons */
          .controls button {
            width: 160px;
            margin-bottom: 10px;
          }
          .controls {
            display: flex;
            flex-direction: column;
            align-items: center;
          }
          .right-panel {
            width: 80%;
            padding: 30px;
            box-sizing: border-box;
          }
          #chart, #humidity-chart {
            width: 100%;
            height: 40vh;
            margin-bottom: 50px;
          }
        </style>
      </head>
      <body>
        <div class="container">
          <div class="left-panel">
            <h1>Sensor Readings</h1>
            <!-- Temperature circle above the controls -->
            <div class="circle temp-circle" id="temp">Loading...</div>
    
            <!-- Control Panel for pausing/unpausing -->
            <div class="controls">
              <button id="toggleTemp">Pause Temperature</button>
              <button id="toggleHumid">Pause Humidity</button>
            </div>
    
            <!-- Humidity circle below the controls -->
            <div class="circle humid-circle" id="humidity">Loading...</div>
          </div>
          <div class="right-panel">
            <div id="chart"></div>
            <div id="humidity-chart"></div>
          </div>
        </div>
    
        <script>
          // Flags to track whether charts are paused
          let tempPaused = false;
          let humidPaused = false;
    
          // Toggle button event handlers
          document.getElementById('toggleTemp').addEventListener('click', function() {
              tempPaused = !tempPaused;
              this.innerText = tempPaused ? 'Unpause Temperature' : 'Pause Temperature';
          });
    
          document.getElementById('toggleHumid').addEventListener('click', function() {
              humidPaused = !humidPaused;
              this.innerText = humidPaused ? 'Unpause Humidity' : 'Pause Humidity';
          });
    
          function updateReadings() {
              fetch('/data')
                  .then(response => response.json())
                  .then(data => {
                      // Update the separate circles with the sensor's readings
                      document.getElementById('temp').innerHTML =
                          data.temperature + data.unit;
                      document.getElementById('humidity').innerHTML =
                          data.humidity + "%";
                  });
          }
    
          function updateChart() {
              fetch('/plot-data')
                  .then(response => response.json())
                  .then(data => {
                      // Update Temperature Graph only if it's not paused
                      if (!tempPaused) {
                          const tempTrace = {
                              x: data.temp_timestamps,
                              y: data.temperatures,
                              type: 'scatter',
                              mode: 'lines+markers',
                              name: 'Temperature',
                              line: { color: 'red' },
                          };
    
                          Plotly.newPlot('chart', [tempTrace], {
                              title: 'Temperature Over Time',
                              xaxis: {
                                  title: 'Time',
                                  tickmode: 'array',
                                  tickvals: data.temp_tickvals,
                                  ticktext: data.temp_ticktext,
                                  automargin: true
                              },
                              yaxis: {
                                  title: 'Temperature (' + data.unit + ')',
                                  automargin: true
                              }
                          });
                      }
    
                      // Update Humidity Graph only if it's not paused
                      if (!humidPaused) {
                          const humTrace = {
                              x: data.humid_timestamps,
                              y: data.humidities,
                              type: 'scatter',
                              mode: 'lines+markers',
                              name: 'Humidity',
                              line: { color: data.humid_color },
                          };
    
                          Plotly.newPlot('humidity-chart', [humTrace], {
                              title: 'Humidity Over Time',
                              xaxis: {
                                  title: 'Time',
                                  tickmode: 'array',
                                  tickvals: data.humid_tickvals,
                                  ticktext: data.humid_ticktext,
                                  automargin: true
                              },
                              yaxis: {
                                  title: 'Humidity (%)',
                                  automargin: true
                              }
                          });
                      }
                  });
          }
    
          // Initial updates for both readings and graphs
          updateReadings();
          updateChart();
    
          // Update every 2 seconds
          setInterval(updateReadings, 2000);
          setInterval(updateChart, 2000);
        </script>
      </body>
    </html>
    '''

# Route: JSON API for JS to fetch data
@app.route('/data')
def data():
    global temperature, humidity, display_fahrenheit
    if temperature is None or humidity is None:
        return jsonify({'temperature': 'N/A', 'humidity': 'N/A', 
                        'unit': "°C" if not display_fahrenheit else "°F"})
    temp = temperature if display_fahrenheit else temperature
    unit = "°F" if display_fahrenheit else "°C"
    return jsonify({
        'temperature': f"{temp:.2f}",
        'humidity': f"{humidity:.2f}",
        'unit': unit
    })

@app.route('/plot-data')
def plot_data():
    global temp_history, humid_history, display_fahrenheit

    temp_labels = [t[0] for t in temp_history]
    temps = [t[1] for t in temp_history]
    unit = "°F" if display_fahrenheit else "°C"

    max_labels = 10
    if len(temp_labels) <= max_labels:
        temp_tickvals = list(range(len(temp_labels)))
        temp_ticktext = temp_labels[:]
    else:
        temp_tickvals = [i * (len(temp_labels) - 1) // (max_labels - 1) for i in range(max_labels)]
        temp_ticktext = [temp_labels[i] for i in temp_tickvals]

    # Humidity data processing
    humid_labels = [h[0] for h in humid_history]
    hums = [h[1] for h in humid_history]

    if len(humid_labels) <= max_labels:
        humid_tickvals = list(range(len(humid_labels)))
        humid_ticktext = humid_labels[:]
    else:
        humid_tickvals = [i * (len(humid_labels) - 1) // (max_labels - 1) for i in range(max_labels)]
        humid_ticktext = [humid_labels[i] for i in humid_tickvals]

    # Determine color: blue if all values are 40-60%, else green
    if all(40 <= h <= 60 for h in hums):
        humid_color = 'blue'
    else:
        humid_color = 'green'

    return jsonify({
        # Temperature graph data
        'temp_timestamps': temp_labels,
        'temperatures': temps,
        'temp_tickvals': temp_tickvals,
        'temp_ticktext': temp_ticktext,
        'unit': unit,
        # Humidity graph data
        'humid_timestamps': humid_labels,
        'humidities': hums,
        'humid_tickvals': humid_tickvals,
        'humid_ticktext': humid_ticktext,
        'humid_color': humid_color
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
