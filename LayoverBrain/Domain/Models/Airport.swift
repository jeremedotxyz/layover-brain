import Foundation
import CoreLocation

/// An airport Layover Brain knows about. Coordinates match the house
/// airport list — copied verbatim, not re-derived.
struct Airport: Identifiable, Codable, Hashable {
    var id: String { code }
    let code: String          // IATA e.g. "ATL"
    let name: String
    let city: String
    let state: String
    let latitude: Double
    let longitude: Double

    var coordinate: CLLocationCoordinate2D {
        CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }
}

// MARK: - Seed data

extension Airport {
    static let all: [Airport] = [
        Airport(code: "ATL", name: "Hartsfield-Jackson Atlanta International", city: "Atlanta", state: "GA",
                latitude: 33.6407, longitude: -84.4277),
        Airport(code: "ORD", name: "O'Hare International Airport", city: "Chicago", state: "IL",
                latitude: 41.9742, longitude: -87.9073),
        Airport(code: "DEN", name: "Denver International Airport", city: "Denver", state: "CO",
                latitude: 39.8561, longitude: -104.6737),
        Airport(code: "SEA", name: "Seattle-Tacoma International Airport", city: "Seattle", state: "WA",
                latitude: 47.4502, longitude: -122.3088),
        Airport(code: "SFO", name: "San Francisco International Airport", city: "San Francisco", state: "CA",
                latitude: 37.6213, longitude: -122.3790),
        Airport(code: "JFK", name: "John F. Kennedy International Airport", city: "New York", state: "NY",
                latitude: 40.6413, longitude: -73.7781),
        Airport(code: "LAX", name: "Los Angeles International Airport", city: "Los Angeles", state: "CA",
                latitude: 33.9425, longitude: -118.4081),
        Airport(code: "MIA", name: "Miami International Airport", city: "Miami", state: "FL",
                latitude: 25.7959, longitude: -80.2870),
        Airport(code: "BOS", name: "Logan International Airport", city: "Boston", state: "MA",
                latitude: 42.3656, longitude: -71.0096),
        Airport(code: "DFW", name: "Dallas/Fort Worth International Airport", city: "Dallas", state: "TX",
                latitude: 32.8998, longitude: -97.0403),
        Airport(code: "ONT", name: "Ontario International Airport", city: "Ontario", state: "CA",
                latitude: 34.0561, longitude: -117.6011),
        Airport(code: "PDX", name: "Portland International Airport", city: "Portland", state: "OR",
                latitude: 45.5898, longitude: -122.5951),
    ]

    static func find(_ code: String) -> Airport? {
        all.first { $0.code == code }
    }
}
