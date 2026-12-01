import sys
from pathlib import Path
# datetime libraries
from datetime import datetime
from geopy import Nominatim
import timezonefinder
from pytz import timezone, utc
import timezonefinder.timezonefinder
# matplotlib to help display our star map
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.patches as patches
# skyfield for star data 
from skyfield.api import Star, load, wgs84
from skyfield.data import hipparcos
from skyfield.projections import build_stereographic_projection
# UI libraries
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout, QSizePolicy, QCheckBox, QComboBox



class StarrySky(QWidget):
        def __init__(self):
                super().__init__()
                self.setWindowTitle("Star Mapper")

                self.setMinimumSize(700, 850)

                self.location_input = QLineEdit()
                self.location_input.setPlaceholderText("City (example: Delhi,  Melbourne etc.)")


                self.year_input = QLineEdit()
                self.year_input.setPlaceholderText("YYYY(year)")

                self.month_input = QLineEdit()
                self.month_input.setPlaceholderText("MM(Month)")

                self.date_input = QLineEdit()
                self.date_input.setPlaceholderText("DD(Date)")

                self.hour_input = QLineEdit()
                self.hour_input.setPlaceholderText("HH(Hours)")

                self.minute_input = QLineEdit()
                self.minute_input.setPlaceholderText("MM(Minutes)")

                
                self.figure = Figure()
                self.figure = Figure(figsize=(6, 6))
                self.canvas = FigureCanvas(self.figure)
                self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)


                self.status = QLabel("Enter details and click button")
                self.button = QPushButton("Generate Star Map")
                self.button.clicked.connect(self.main_app)

                self.year_range = QComboBox()
                self.year_range.addItem("1900 to 2050", 1)
                self.year_range.addItem("1849 to 2150", 2)
                self.year_range.addItem("1550 to 2650", 3)
                self.year_range.addItem("13200 BCE(to be entered as negative values) to 17191 AD(Warning time & data becomes in accurate in -ve and far future years)", 4)

                self.downloadCheckBox = QCheckBox(text="Download star image on generation")

                # Error label
                self.error_label = QLabel("")
                self.error_label.setStyleSheet("color: red;")
                self.error_label.hide() 

                layout = QVBoxLayout()
                date_layout = QHBoxLayout()
                time_layout = QHBoxLayout()

                date_layout.addWidget(self.year_input)
                date_layout.addWidget(self.month_input)
                date_layout.addWidget(self.date_input)

                time_layout.addWidget(self.hour_input)
                time_layout.addWidget(self.minute_input)

                layout.addWidget(self.location_input)
                layout.addLayout(date_layout)
                layout.addLayout(time_layout)
                layout.addWidget(self.year_range)
                layout.addWidget(self.error_label)
                layout.addWidget(self.button)
                layout.addWidget(self.status)
                layout.addWidget(self.canvas)
                layout.addWidget(self.downloadCheckBox)

                self.setLayout(layout)

        def show_error(self, text):
                print("Error")
                self.error_label.setText(text)
                self.error_label.show()

        def validate(self, field, name, minimum, maximum) -> int:
                try:
                        x = int(field)
                except:
                        self.show_error(f"{name} is supposed to be an integer, please tell me you know this?")
                        raise ValueError(f"{name} must be an integer.")
                if not minimum <= int(field) <= maximum:
                        self.show_error(f"{name} is supposed to be between {minimum} and {maximum}, please don't tell me you need to be lectured on this?")
                        raise ValueError(f"{name} not in range.")
                return x

        def main_app(self):
                self.error_label.clear()
                self.error_label.hide()

                ephemeris_files = {1: ["data\\de421.bsp", 1900, 2050],
                                        2: ["data\\de440s.bsp", 1849, 2150],
                                        3: ["data\\de440.bsp", 1550, 2650],
                                        4: ["data\\de441.bsp", -13200, 17191]}

                ephemeris_file, ephemeris_file_num = ephemeris_files[self.year_range.currentData()][0], self.year_range.currentData()

                try:
                        year = self.validate(self.year_input.text(), "Year", ephemeris_files[ephemeris_file_num][1], ephemeris_files[ephemeris_file_num][2])
                        month = self.validate(self.month_input.text(), "Month", 1, 12) 
                        date = self.validate(self.date_input.text(), "Date", 1, 31) 
                        hour = self.validate(self.hour_input.text(), "Hour", 0, 24) 
                        minute = self.validate(self.minute_input.text(), "Minute", 0, 59)
                except ValueError as e:
                        print(e)
                        return

                if 2650 > year > 1549 and self.year_range.currentData() == 4:
                        ephemeris_file = ephemeris_files[3]

                print(ephemeris_file)

                #loads up stars dataset from the hipparcos catalog
                with load.open(hipparcos.URL) as f:
                        stars = hipparcos.load_dataframe(f)

                #Loading location and makingg instance for geopy and geoname
                locator = Nominatim(user_agent='IcyLocator')
                tf = timezonefinder.TimezoneFinder()

                location = self.location_input.text()
                time = f"{year}-{month}-{date} {hour}:{minute}"
                
                #defaults
                #location = 'Melbourne'
                #time = "2025-12-31 00:00"

                location = locator.geocode(location)
                lat, lon = location.latitude, location.longitude

                localzone = tf.certain_timezone_at(lat=lat, lng=lon)
                local = timezone(localzone)

                if self.year_range.currentData() == 4 and (year < 0 or 9999 < year):
                        ts = load.timescale()
                        to = ts.utc(year + 1, month, date)
                        print(to)
                else:
                        time = datetime.strptime(time, '%Y-%m-%d %H:%M')
                        localtime = local.localize(time, is_dst=None)
                        utc_time = localtime.astimezone(utc)
                        print(utc_time)

                        ts = load.timescale()
                        to = ts.from_datetime(utc_time)

                observer = wgs84.latlon(latitude_degrees=lat, longitude_degrees=lon).at(to)
                position = observer.from_altaz(alt_degrees=90, az_degrees=0)

                es = load(ephemeris_file) # loads respective postion of earth and sun
                
                #loading up the locations of sun, earth and observer and time of the observation
                earth = es['earth']
                sun = es['sun']

                #loading star data

                #generating placeholder star

                if self.year_range.currentData() == 4:
                        center = earth.at(to)
                else:
                        ra, dec, distance = observer.radec()
                        placeholder_object = Star(ra=ra, dec=dec)

                        center = earth.at(to).observe(placeholder_object)
                projection = build_stereographic_projection(center)

                star_positions = earth.at(to).observe(Star.from_dataframe(stars))
                stars['x'], stars['y'] = projection(star_positions)


                #plotting time
                plot_size = 8
                max_size_star = 50
                min_magnitude = 20 #star brightness magnitude

                br_stars = (stars.magnitude <= min_magnitude)
                magnitude = stars['magnitude'][br_stars]

                self.figure.clear()
                ax = self.figure.add_subplot(111)    

                # fig, ax = plt.subplots(figsize=(plot_size*2, plot_size))
                
                ax.set_facecolor("black")
                self.figure.patch.set_facecolor("black")
                border = plt.Rectangle((-1, -1), plot_size*2, plot_size, color='black', fill=True)

                ax.add_patch(border)

                star_size = max_size_star * 10 ** (magnitude / -2.5) #formula to calculate star brightness 
                scatter = ax.scatter(stars['x'][br_stars], stars['y'][br_stars], s=star_size, marker='.', color='white', linewidths=0, zorder=2)

                #horizon = plt.Rectangle((-1, -1), plot_size, plot_size, transform=ax.transData)
                #scatter.set_clip_path(horizon)
                circle = patches.Circle((0, 0), 1, transform=ax.transData)
                scatter.set_clip_path(circle)
                #for col in ax.collections:
                #        col.set_clip_path(horizon)

                ax.set_xlim(-1, 1)
                ax.set_ylim(-1, 1)

                ax.set_aspect('equal', adjustable='box')
                ax.margins(0)
                plt.axis('off')

                ax.set_position([0, 0, 1, 1])
                self.figure.subplots_adjust(left=0, right=1, top=1, bottom=0)

                #plt.show()

                self.status.setText("Star map generated!")
                self.canvas.draw()

                if self.downloadCheckBox.isChecked():
                        try:
                                self.figure.savefig(f"Starmaps\\{self.location_input.text()}\\{self.year_input.text()}.png", dpi=600, transparent=True)
                        except:
                                folder_path = Path(f"Starmaps\\{self.location_input.text()}")
                                folder_path.mkdir(parents=True, exist_ok=True)
                                self.figure.savefig(f"Starmaps\\{self.location_input.text()}\\{year}-{month}-{date}.png", dpi=600, transparent=True)

final = QApplication(sys.argv)
Starapp_window = StarrySky()
Starapp_window.show()
sys.exit(final.exec_())



