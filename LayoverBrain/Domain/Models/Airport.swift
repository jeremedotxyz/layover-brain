import Foundation
import CoreLocation

/// An airport Layover Brain knows about. Mirrors the TerminalEats house
/// airport list exactly — same 12 airports, coordinates, terminals, and
/// re-security notes — copied verbatim, not re-derived.
struct Airport: Identifiable, Codable, Hashable {
    var id: String { code }
    /// IATA code.
    let code: String
    let name: String
    let city: String
    let state: String
    let latitude: Double
    let longitude: Double
    let terminals: [TerminalInfo]
    /// True when a passenger can walk between terminals without leaving security.
    let hasConnectedTerminals: Bool
    /// Why changing terminals means clearing security again, when that is the case.
    let resecurityNote: String?

    var coordinate: CLLocationCoordinate2D {
        CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }
}

struct TerminalInfo: Identifiable, Codable, Hashable {
    var id: String { name }
    let name: String
    let shortName: String
    let airlines: [String]
}

extension Airport {
    static let all: [Airport] = [
        Airport(code: "ATL", name: "Hartsfield-Jackson Atlanta International", city: "Atlanta", state: "GA",
                latitude: 33.6407, longitude: -84.4277,
                terminals: [
                    TerminalInfo(name: "Main Terminal", shortName: "MAIN", airlines: ["All"]),
                    TerminalInfo(name: "Concourse A", shortName: "A", airlines: ["Delta domestic"]),
                    TerminalInfo(name: "Concourse B", shortName: "B", airlines: ["Delta domestic"]),
                    TerminalInfo(name: "Concourse C", shortName: "C", airlines: ["Delta domestic"]),
                    TerminalInfo(name: "Concourse D", shortName: "D", airlines: ["Delta domestic"]),
                    TerminalInfo(name: "Concourse E", shortName: "E", airlines: ["Delta intl", "Other"]),
                    TerminalInfo(name: "Concourse F", shortName: "F", airlines: ["Southwest"]),
                    TerminalInfo(name: "Concourse T", shortName: "T", airlines: ["Frontier", "Spirit"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),

        Airport(code: "ORD", name: "O'Hare International Airport", city: "Chicago", state: "IL",
                latitude: 41.9742, longitude: -87.9073,
                terminals: [
                    TerminalInfo(name: "Terminal 1", shortName: "T1", airlines: ["United"]),
                    TerminalInfo(name: "Terminal 2", shortName: "T2", airlines: ["Delta", "American regional"]),
                    TerminalInfo(name: "Terminal 3", shortName: "T3", airlines: ["American"]),
                    TerminalInfo(name: "Terminal 5", shortName: "T5", airlines: ["International"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: "T5 (International) is NOT connected airside to T1/2/3."),

        Airport(code: "DEN", name: "Denver International Airport", city: "Denver", state: "CO",
                latitude: 39.8561, longitude: -104.6737,
                terminals: [
                    TerminalInfo(name: "Jeppesen Terminal", shortName: "MAIN", airlines: ["Check-in only"]),
                    TerminalInfo(name: "Concourse A", shortName: "A", airlines: ["United", "Southwest"]),
                    TerminalInfo(name: "Concourse B", shortName: "B", airlines: ["United hub"]),
                    TerminalInfo(name: "Concourse C", shortName: "C", airlines: ["Frontier", "Delta", "American"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),

        Airport(code: "SEA", name: "Seattle-Tacoma International Airport", city: "Seattle", state: "WA",
                latitude: 47.4502, longitude: -122.3088,
                terminals: [
                    TerminalInfo(name: "Main Terminal", shortName: "MAIN", airlines: ["All"]),
                    TerminalInfo(name: "Concourse A", shortName: "A", airlines: ["Alaska", "Horizon"]),
                    TerminalInfo(name: "Concourse B", shortName: "B", airlines: ["Alaska hub"]),
                    TerminalInfo(name: "Concourse C", shortName: "C", airlines: ["United", "Delta"]),
                    TerminalInfo(name: "Concourse D", shortName: "D", airlines: ["Southwest"]),
                    TerminalInfo(name: "Concourse N", shortName: "N", airlines: ["Alaska"]),
                    TerminalInfo(name: "Concourse S", shortName: "S", airlines: ["International"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),

        Airport(code: "SFO", name: "San Francisco International Airport", city: "San Francisco", state: "CA",
                latitude: 37.6213, longitude: -122.3790,
                terminals: [
                    TerminalInfo(name: "Terminal 1", shortName: "T1", airlines: ["Southwest", "Delta"]),
                    TerminalInfo(name: "Terminal 2", shortName: "T2", airlines: ["American", "Alaska"]),
                    TerminalInfo(name: "Terminal 3", shortName: "T3", airlines: ["United"]),
                    TerminalInfo(name: "International Terminal", shortName: "INTL", airlines: ["International + United"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),

        Airport(code: "JFK", name: "John F. Kennedy International Airport", city: "New York", state: "NY",
                latitude: 40.6413, longitude: -73.7781,
                terminals: [
                    TerminalInfo(name: "Terminal 1", shortName: "T1", airlines: ["Lufthansa", "Korean", "Air France"]),
                    TerminalInfo(name: "Terminal 4", shortName: "T4", airlines: ["Delta hub", "International"]),
                    TerminalInfo(name: "Terminal 5", shortName: "T5", airlines: ["JetBlue"]),
                    TerminalInfo(name: "Terminal 7", shortName: "T7", airlines: ["British Airways"]),
                    TerminalInfo(name: "Terminal 8", shortName: "T8", airlines: ["American", "British Airways"]),
                ],
                hasConnectedTerminals: false,
                resecurityNote: "JFK terminals are NOT connected airside. You must exit security and re-enter to change terminals."),

        Airport(code: "LAX", name: "Los Angeles International Airport", city: "Los Angeles", state: "CA",
                latitude: 33.9425, longitude: -118.4081,
                terminals: [
                    TerminalInfo(name: "Terminal 1", shortName: "T1", airlines: ["Southwest"]),
                    TerminalInfo(name: "Terminal 2", shortName: "T2", airlines: ["Delta"]),
                    TerminalInfo(name: "Terminal 3", shortName: "T3", airlines: ["Delta", "Alaska"]),
                    TerminalInfo(name: "Terminal 4", shortName: "T4", airlines: ["American"]),
                    TerminalInfo(name: "Terminal 5", shortName: "T5", airlines: ["American"]),
                    TerminalInfo(name: "Terminal 6", shortName: "T6", airlines: ["United"]),
                    TerminalInfo(name: "Terminal 7", shortName: "T7", airlines: ["United"]),
                    TerminalInfo(name: "Tom Bradley International", shortName: "TBIT", airlines: ["International"]),
                ],
                hasConnectedTerminals: false,
                resecurityNote: "LAX terminals are NOT connected airside (connector under construction). Re-entry required between most terminals."),

        Airport(code: "MIA", name: "Miami International Airport", city: "Miami", state: "FL",
                latitude: 25.7959, longitude: -80.2870,
                terminals: [
                    TerminalInfo(name: "North Terminal (D)", shortName: "D", airlines: ["American hub"]),
                    TerminalInfo(name: "Central Terminal (E-H)", shortName: "E-H", airlines: ["International"]),
                    TerminalInfo(name: "South Terminal (J)", shortName: "J", airlines: ["International"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),

        Airport(code: "BOS", name: "Logan International Airport", city: "Boston", state: "MA",
                latitude: 42.3656, longitude: -71.0096,
                terminals: [
                    TerminalInfo(name: "Terminal A", shortName: "A", airlines: ["Delta"]),
                    TerminalInfo(name: "Terminal B", shortName: "B", airlines: ["United", "Southwest"]),
                    TerminalInfo(name: "Terminal C", shortName: "C", airlines: ["JetBlue", "Alaska"]),
                    TerminalInfo(name: "Terminal E", shortName: "E", airlines: ["International"]),
                ],
                hasConnectedTerminals: false,
                resecurityNote: "BOS terminals A/B/C/E are NOT connected airside."),

        Airport(code: "DFW", name: "Dallas/Fort Worth International Airport", city: "Dallas", state: "TX",
                latitude: 32.8998, longitude: -97.0403,
                terminals: [
                    TerminalInfo(name: "Terminal A", shortName: "A", airlines: ["American"]),
                    TerminalInfo(name: "Terminal B", shortName: "B", airlines: ["American"]),
                    TerminalInfo(name: "Terminal C", shortName: "C", airlines: ["American"]),
                    TerminalInfo(name: "Terminal D", shortName: "D", airlines: ["American international"]),
                    TerminalInfo(name: "Terminal E", shortName: "E", airlines: ["Southwest", "other"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),

        Airport(code: "ONT", name: "Ontario International Airport", city: "Ontario", state: "CA",
                latitude: 34.0561, longitude: -117.6011,
                terminals: [
                    TerminalInfo(name: "Terminal 2", shortName: "T2", airlines: ["Alaska", "Avianca", "China Airlines", "Delta", "Frontier", "JetBlue", "United", "Volaris"]),
                    TerminalInfo(name: "Terminal 4", shortName: "T4", airlines: ["American", "Southwest", "STARLUX"]),
                ],
                hasConnectedTerminals: false,
                resecurityNote: "ONT terminals are NOT connected airside. You must exit security and re-enter to change terminals."),

        Airport(code: "PDX", name: "Portland International Airport", city: "Portland", state: "OR",
                latitude: 45.5898, longitude: -122.5951,
                terminals: [
                    TerminalInfo(name: "Main Terminal", shortName: "MAIN", airlines: ["All"]),
                    TerminalInfo(name: "Concourse B", shortName: "B", airlines: ["Alaska"]),
                    TerminalInfo(name: "Concourse C", shortName: "C", airlines: ["Alaska", "American", "Hawaiian", "JetBlue"]),
                    TerminalInfo(name: "Concourse D", shortName: "D", airlines: ["Delta", "International"]),
                    TerminalInfo(name: "Concourse E", shortName: "E", airlines: ["Southwest", "United"]),
                    TerminalInfo(name: "North Concession Hall", shortName: "NORTH", airlines: ["Dining"]),
                    TerminalInfo(name: "South Concession Hall", shortName: "SOUTH", airlines: ["Dining"]),
                ],
                hasConnectedTerminals: true,
                resecurityNote: nil),
    ]

    /// IATA lookup. Matching is case-insensitive.
    static func find(_ code: String) -> Airport? {
        let normalized = code.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
        return all.first { $0.code == normalized }
    }
}
