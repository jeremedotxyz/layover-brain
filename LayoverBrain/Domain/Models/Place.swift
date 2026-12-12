import Foundation
import CoreLocation
import MapKit

/// Somewhere to go near a hotel. No rating or review count.
struct Place: Identifiable, Hashable, Sendable {
    let name: String
    let category: PlaceCategory
    let address: String?
    let latitude: Double
    let longitude: Double
    let distance: Miles

    var id: String {
        "\(category.rawValue)|\(MapResultKey.make(name: name, latitude: latitude, longitude: longitude))"
    }

    var coordinate: CLLocationCoordinate2D {
        CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }

    init(mapItem: MKMapItem, category: PlaceCategory, hotel: Hotel) {
        self.name = mapItem.name ?? "Unnamed place"
        self.category = category
        self.address = mapItem.placemark.title
        self.latitude = mapItem.placemark.coordinate.latitude
        self.longitude = mapItem.placemark.coordinate.longitude

        let placeLocation = CLLocation(latitude: latitude, longitude: longitude)
        let hotelLocation = CLLocation(latitude: hotel.latitude, longitude: hotel.longitude)
        self.distance = Miles(meters: placeLocation.distance(from: hotelLocation))
    }
}

enum PlaceCategory: String, CaseIterable, Identifiable, Sendable {
    case attractions
    case foodDrink
    case parks

    var id: String { rawValue }

    var title: String {
        switch self {
        case .attractions: return "things to see"
        case .foodDrink: return "food & drink"
        case .parks: return "parks & viewpoints"
        }
    }

    var systemImage: String {
        switch self {
        case .attractions: return "star.fill"
        case .foodDrink: return "fork.knife"
        case .parks: return "tree.fill"
        }
    }

    /// The natural-language query MapKit gets for this category.
    var searchQuery: String {
        switch self {
        case .attractions: return "tourist attractions"
        case .foodDrink: return "restaurants"
        case .parks: return "parks"
        }
    }
}

/// Places grouped by category. A category with no entry is empty.
struct NearbyHighlights {
    private var placesByCategory: [PlaceCategory: [Place]]

    init(placesByCategory: [PlaceCategory: [Place]] = [:]) {
        self.placesByCategory = placesByCategory
    }

    var isEmpty: Bool {
        placesByCategory.values.allSatisfy { $0.isEmpty }
    }

    func places(for category: PlaceCategory) -> [Place] {
        placesByCategory[category] ?? []
    }
}
