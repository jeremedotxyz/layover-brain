import CoreLocation
import Foundation
import MapKit

/// A statute-mile length. Conversions go through Foundation so call sites
/// cannot drift onto a hand-rolled meters factor.
struct Miles: Hashable, Sendable, Comparable {
    var value: Double

    init(_ value: Double) {
        self.value = value
    }

    init(meters: CLLocationDistance) {
        value = Measurement(value: meters, unit: UnitLength.meters)
            .converted(to: .miles)
            .value
    }

    var meters: CLLocationDistance {
        Measurement(value: value, unit: UnitLength.miles)
            .converted(to: .meters)
            .value
    }

    var formatted: String {
        String(format: "%.1f mi", value)
    }

    /// Whole counts stay whole; every other value keeps one decimal.
    var labeled: String {
        if value == value.rounded() {
            return "\(Int(value)) miles"
        }
        return String(format: "%.1f miles", value)
    }

    static func < (lhs: Miles, rhs: Miles) -> Bool {
        lhs.value < rhs.value
    }
}

/// Shared search lifecycle for hotel and place lookups.
enum SearchState: Equatable {
    case idle
    case loading
    case loaded
    case empty
    case failed(String)
}

/// Identity for a MapKit result. Name plus coordinates rounded to four
/// decimals, so the same pin cannot show up twice under a fresh random id.
enum MapResultKey {
    static func make(name: String, latitude: Double, longitude: Double) -> String {
        "\(name.lowercased())|\(coordinate(latitude))|\(coordinate(longitude))"
    }

    private static func coordinate(_ value: Double) -> String {
        String(format: "%.4f", value)
    }
}

/// MapKit searches a box. The span is the diameter so the box covers
/// `radius` around `center`. Callers still drop points outside `radius`.
func searchRegion(center: CLLocationCoordinate2D, radius: Miles) -> MKCoordinateRegion {
    let meters = radius.meters
    return MKCoordinateRegion(
        center: center,
        latitudinalMeters: meters * 2,
        longitudinalMeters: meters * 2
    )
}
